import asyncio
from contextlib import contextmanager
import shlex
import sys
import argparse
import termios
from types import SimpleNamespace
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table
from rich.markup import escape
from prompt_toolkit import PromptSession
from prompt_toolkit.completion import Completer, Completion
from prompt_toolkit.document import Document
from prompt_toolkit.history import InMemoryHistory
from prompt_toolkit.styles import Style

from agent_octopus.config import load_settings, get_model
from agent_octopus.models import SessionContext, ComCommand, HandoffRequest, SpecialistName
from agent_octopus.com_cli import run_com_list, run_com_get, category_sort_key, filter_commands_for_specialist
from agent_octopus.specialists import SPECIALISTS, SpecialistDefinition, apply_readability_pass, execute_specialist_handoff
from agent_octopus.orchestrator import CINDERBLOCK_SAVE_COMMANDS, CINDERBLOCK_SAVE_TO_NOTEBOOK_COMMANDS
from agent_octopus.observability import setup_observability
from agent_octopus.plan_parser import extract_plan_options, PlanOption
from agent_octopus.tools import (
    EnhancedReadabilitySignal,
    ExitAppSignal,
    RestartSessionSignal,
    SaveResearchSignal,
    SaveToNotebookSignal,
    make_exit_bottom_toolbar,
    make_global_key_bindings,
    make_repl_bottom_toolbar,
    make_repl_key_bindings,
    prompt_with_plan_selector,
    track_status,
)


CATEGORY_HEADER_STYLE: str = "bold magenta"


@contextmanager
def preserve_terminal_state():
    """
    Saves and restores POSIX terminal attributes around subprocess/MCP work
    when stdin is a TTY, preventing child processes from leaving the terminal
    in a corrupted mode before prompt_toolkit prompts.
    """
    fd = None
    saved_attrs = None
    try:
        if sys.stdin is not None and sys.stdin.isatty():
            fd = sys.stdin.fileno()
            saved_attrs = termios.tcgetattr(fd)
    except (OSError, ValueError, termios.error):
        fd = None
        saved_attrs = None

    try:
        yield
    finally:
        if fd is not None and saved_attrs is not None:
            try:
                termios.tcsetattr(fd, termios.TCSANOW, saved_attrs)
            except (OSError, ValueError, termios.error):
                pass


def render_grouped_commands_table(commands: list[ComCommand]) -> Table:
    """
    Renders a unified Rich Table grouping commands by category with uniform
    colored category section header rows, aligned columns, and sequential numbering.
    """
    table = Table(
        title="🐙 Octopus CLI - Available Commands",
        title_style="bold magenta",
        header_style="bold cyan",
        border_style="dim",
        expand=True,
    )
    table.add_column("#", style="dim cyan", width=4, justify="right")
    table.add_column("Command Name", style="bold cyan", width=22)
    table.add_column("Args", style="green", width=14)
    table.add_column("Description", style="white")

    # Group commands by category
    categories: dict[str, list[ComCommand]] = {}
    for cmd in commands:
        categories.setdefault(cmd.category, []).append(cmd)

    # Ensure 'General' category is always at the top and 'Help' is always at the bottom
    sorted_cat_names = sorted(categories.keys(), key=category_sort_key)

    first = True
    for cat in sorted_cat_names:
        cat_cmds = categories[cat]
        if not first:
            table.add_section()
        first = False
        table.add_row(
            "",
            f"[{CATEGORY_HEADER_STYLE}]{cat.upper()}[/{CATEGORY_HEADER_STYLE}]",
            "",
            "",
        )
        for cmd in cat_cmds:
            table.add_row(
                str(cmd.index),
                escape(cmd.name),
                escape(cmd.args.strip("`")),
                escape(cmd.description),
            )

    return table


def resolve_user_input(
    user_input: str,
    plan_options: list[PlanOption],
    commands: list[ComCommand],
    console: Console | None = None,
) -> str:
    """
    Resolves user input, mapping index numbers to active plan options (if present)
    or global session commands (if no plan is active).
    """
    parts = user_input.split(maxsplit=1)
    if not parts or not parts[0].isdigit():
        return user_input

    idx = int(parts[0])
    extra_args = parts[1] if len(parts) > 1 else ""

    if plan_options:
        matched_plan = next((opt for opt in plan_options if opt.index == idx), None)
        if matched_plan:
            if console:
                console.print(f"[dim]Mapped choice #{idx} to {matched_plan.title}[/dim]")
            choice_text = matched_plan.raw_text or matched_plan.action_text
            if user_input.strip() == str(idx):
                return choice_text
            elif user_input.startswith(choice_text):
                return user_input
            else:
                return f"{choice_text} {extra_args}".strip()
        # Per grill-me decision: unrecognized numbers pass through directly as free-form text
        return user_input

    matched_cmd = next((c for c in commands if c.index == idx), None)
    if matched_cmd:
        if console:
            console.print(f"[dim]Mapped choice #{idx} to {matched_cmd.name}[/dim]")
        return f"{matched_cmd.name} {extra_args}".strip()

    return user_input


def resolve_com_command_prompt(
    user_input: str,
    commands: list[ComCommand],
    com_bin: str = "com",
) -> tuple[str, str | None]:
    """
    If user_input invokes a `$$<name>` command belonging to `commands`,
    parses its arguments with `shlex.split`, runs `com get <name> [args...]`,
    and returns `(interpolated_prompt, None)`.

    Returns `("", error_message)` if quoting is invalid or `com get` fails,
    or `(user_input, None)` if the input is not a matching `$$` command.
    """
    stripped = user_input.strip()
    if not stripped.startswith("$$"):
        return user_input, None

    parts = stripped.split(maxsplit=1)
    cmd_token = parts[0]
    remainder = parts[1] if len(parts) > 1 else ""

    matched_cmd = next(
        (c for c in commands if c.name.lower() == cmd_token.lower()),
        None,
    )
    if not matched_cmd:
        return user_input, None

    try:
        parsed_args = shlex.split(remainder) if remainder else []
    except ValueError as e:
        return "", f"Error: Invalid argument quoting for `{matched_cmd.name}`: {e}"

    output = run_com_get(matched_cmd.raw_name, args=parsed_args, com_bin=com_bin)
    if output.startswith("Error:"):
        return "", output

    return output, None


class OctoCommandCompleter(Completer):
    """
    Interactive popup completer for prompt_toolkit.
    Prefix-triggered: triggers when typing '$' or explicitly pressing Tab,
    matching against available command names and showing category badges.
    """

    def __init__(self, commands: list[ComCommand]):
        self.commands = commands

    def get_completions(self, document: Document, complete_event):
        word = document.get_word_before_cursor(WORD=True)
        is_tab = complete_event.completion_requested
        is_dollar_prefix = word.startswith("$")

        if not (is_tab or is_dollar_prefix):
            return

        query = word.lower()
        for cmd in self.commands:
            if not query or query in cmd.name.lower() or query in cmd.raw_name.lower():
                display_meta = f"[{cmd.category}] {cmd.args} — {cmd.description}"
                start_pos = -len(word) if word else 0
                yield Completion(
                    text=f"{cmd.name} ",
                    start_position=start_pos,
                    display=cmd.name,
                    display_meta=display_meta,
                )


def get_selectable_specialists() -> list[SpecialistDefinition]:
    """Returns all specialists that can be selected by the user at startup."""
    return [spec for spec in SPECIALISTS.values() if spec.user_selectable]


def resolve_specialist_choice(
    choice: str,
    specialists: list[SpecialistDefinition],
) -> SpecialistDefinition | None:
    """Resolves a user's specialist selection by 1-based index or name."""
    cleaned = choice.strip()
    if not cleaned:
        return None
    if cleaned.isdigit():
        idx = int(cleaned)
        if 1 <= idx <= len(specialists):
            return specialists[idx - 1]
        return None
    lowered = cleaned.lower()
    for spec in specialists:
        if spec.name.lower() == lowered:
            return spec
    return None


async def select_specialist_interactive(
    console: Console,
    prompt_session: PromptSession,
    specialists: list[SpecialistDefinition],
) -> SpecialistDefinition:
    """Prompts the user at startup to choose a specialist for the session."""
    table = Table(
        title="Choose a Specialist",
        title_style="bold magenta",
        header_style="bold cyan",
        border_style="dim",
        expand=True,
    )
    table.add_column("#", style="dim cyan", width=4, justify="right")
    table.add_column("Specialist", style="bold cyan", width=16)
    table.add_column("Description", style="white")

    for i, spec in enumerate(specialists, start=1):
        table.add_row(str(i), escape(spec.name), escape(spec.description))

    console.print()
    console.print(table)
    console.print()

    while True:
        raw = (await prompt_session.prompt_async("Select specialist (# or name) > ")).strip()
        matched = resolve_specialist_choice(raw, specialists)
        if matched is not None:
            return matched
        console.print("[yellow]Invalid selection. Enter a number or specialist name.[/yellow]")


async def async_main():
    parser = argparse.ArgumentParser(description="Octopus Multi-Agent CLI")
    parser.add_argument("--model", type=str, help="Override OLLAMA_MODEL")
    parser.add_argument("--api-base", type=str, help="Override OLLAMA_API_BASE")
    parser.add_argument("--mcp-config", type=str, help="Override MCP_CONFIG_PATH")
    parser.add_argument("--specialist", type=str, help="Specialist name to talk to")
    parser.add_argument("-c", "--once", type=str, help="Run single command and exit")
    parser.add_argument(
        "--logfire-console",
        action="store_true",
        help="Display live Logfire spans in the terminal console",
    )
    args = parser.parse_args()

    setup_observability(console=True if args.logfire_console else None)

    settings = load_settings()
    if args.model:
        settings.ollama_model = args.model
    if args.api_base:
        settings.ollama_api_base = args.api_base
    if args.mcp_config:
        settings.mcp_config_path = args.mcp_config

    console = Console()
    console.print(
        Panel.fit(
            f"[bold cyan]🐙 Agent Octopus[/bold cyan]\n"
            f"[dim]Model: {settings.ollama_model} @ {settings.ollama_api_base}[/dim]",
            border_style="cyan",
        )
    )

    # 1. First thing: execute `com list`
    try:
        raw_list, parsed_cmds = run_com_list(com_bin=settings.com_bin)
    except Exception as e:
        console.print(f"[bold red]Error running com list:[/bold red] {e}")
        sys.exit(1)

    selectable = get_selectable_specialists()
    prompt_style = Style.from_dict({
        "completion-menu.completion": "bg:#262626 #e0e0e0",
        "completion-menu.completion.current": "bg:#005f87 #ffffff bold",
        "completion-menu.meta.completion": "bg:#1a1a1a #9e9e9e italic",
        "completion-menu.meta.completion.current": "bg:#004060 #5fd7ff bold",
    })

    while True:
        session = SessionContext(
            settings=settings,
            console=console,
            commands=parsed_cmds,
        )

        if args.specialist:
            selected_specialist = resolve_specialist_choice(args.specialist, selectable)
            if selected_specialist is None:
                console.print(f"[bold red]Unknown or non-selectable specialist:[/bold red] {args.specialist}")
                sys.exit(1)
        elif args.once:
            console.print("[bold red]--specialist is required when using -c/--once.[/bold red]")
            sys.exit(1)
        else:
            selector_session = PromptSession(
                history=InMemoryHistory(),
                style=prompt_style,
                key_bindings=make_global_key_bindings(),
                bottom_toolbar=make_exit_bottom_toolbar(),
            )
            try:
                selected_specialist = await select_specialist_interactive(
                    console, selector_session, selectable
                )
            except (KeyboardInterrupt, EOFError, ExitAppSignal):
                console.print("\n[dim]Exiting Agent Octopus. Goodbye![/dim]")
                return

        filtered_cmds = filter_commands_for_specialist(parsed_cmds, selected_specialist.com_categories)

        console.print(
            f"\n[bold green]Active specialist:[/bold green] [cyan]{selected_specialist.name}[/cyan] "
            f"[dim]({len(filtered_cmds)} $$ command(s) available)[/dim]\n"
        )

        # If single shot execution was requested via -c / --once
        if args.once:
            resolved_input = resolve_user_input(
                user_input=args.once,
                plan_options=[],
                commands=filtered_cmds,
                console=console,
            )
            resolved_prompt, cmd_err = resolve_com_command_prompt(
                resolved_input,
                filtered_cmds,
                com_bin=settings.com_bin,
            )
            if cmd_err:
                console.print(f"[bold red]{escape(cmd_err)}[/bold red]")
                return

            with track_status(session, f"[bold green]{selected_specialist.name} thinking...[/bold green]"):
                res = await execute_specialist_handoff(
                    SimpleNamespace(deps=session),
                    HandoffRequest(specialist=selected_specialist.name, task=resolved_prompt),
                )
            console.print()
            console.print(Markdown(str(res.output)))
            console.print()
            return

        # 2. Interactive REPL Loop
        completer = OctoCommandCompleter(filtered_cmds)
        prompt_session = PromptSession(
            history=InMemoryHistory(),
            completer=completer,
            complete_while_typing=True,
            style=prompt_style,
            key_bindings=make_repl_key_bindings(),
            bottom_toolbar=make_repl_bottom_toolbar(),
        )

        active_plan_options: list[PlanOption] = []
        restart_session = False

        while True:
            current_plan_options = list(active_plan_options)
            try:
                if active_plan_options:
                    user_input = (await prompt_with_plan_selector(
                        prompt_session,
                        f"🐙 {selected_specialist.name} > ",
                        active_plan_options,
                    )).strip()
                    active_plan_options = []
                else:
                    user_input = (await prompt_session.prompt_async(f"🐙 {selected_specialist.name} > ")).strip()
            except SaveResearchSignal:
                try:
                    await handle_save_research(session, selected_specialist, console)
                except Exception as e:
                    console.print(f"[bold red]Error saving research:[/bold red] {e}")
                continue
            except SaveToNotebookSignal:
                try:
                    await handle_save_to_notebook(session, selected_specialist, console)
                except Exception as e:
                    console.print(f"[bold red]Error saving to notebook:[/bold red] {e}")
                continue
            except EnhancedReadabilitySignal:
                try:
                    await handle_enhanced_readability(session, console)
                except Exception as e:
                    console.print(f"[bold red]Error enhancing readability:[/bold red] {e}")
                continue
            except RestartSessionSignal:
                console.print("\n[dim]Starting a new session...[/dim]\n")
                restart_session = True
                break
            except (KeyboardInterrupt, EOFError, ExitAppSignal):
                console.print("\n[dim]Exiting Agent Octopus. Goodbye![/dim]")
                return

            if not user_input:
                continue
            if user_input.lower() in ("exit", "quit", "q"):
                console.print("[dim]Goodbye![/dim]")
                return

            # Resolve numeric options (plan options take exclusive precedence when active)
            user_input = resolve_user_input(
                user_input=user_input,
                plan_options=current_plan_options,
                commands=filtered_cmds,
                console=console,
            )

            resolved_prompt, cmd_err = resolve_com_command_prompt(
                user_input,
                filtered_cmds,
                com_bin=settings.com_bin,
            )
            if cmd_err:
                console.print(f"[bold red]{escape(cmd_err)}[/bold red]")
                continue

            try:
                with preserve_terminal_state(), track_status(
                    session, f"[bold green]{selected_specialist.name} thinking...[/bold green]"
                ):
                    result = await execute_specialist_handoff(
                        SimpleNamespace(deps=session),
                        HandoffRequest(specialist=selected_specialist.name, task=resolved_prompt),
                    )

                console.print()
                console.print(Markdown(str(result.output)))
                console.print()

                # Check if output contains a plan to offer in the next prompt turn
                active_plan_options = extract_plan_options(str(result.output))
            except Exception as e:
                console.print(f"[bold red]Error during agent execution:[/bold red] {e}")

        if not restart_session:
            break


async def handle_enhanced_readability(
    session: SessionContext,
    console: Console,
) -> None:
    """
    Manual readability pass triggered by Ctrl+E:
    Rewrites the latest specialist output in `session.shared_ledger`, displays it,
    and updates the ledger entry so Ctrl+S saves the enhanced version.
    """
    if not session.shared_ledger:
        console.print("[yellow]Nothing to enhance yet — run a specialist query first.[/yellow]")
        return

    latest = session.shared_ledger[-1]
    ctx = SimpleNamespace(deps=session)
    with preserve_terminal_state(), track_status(
        session, "[bold green]Enhancing readability...[/bold green]"
    ):
        enhanced_output = await apply_readability_pass(
            ctx, latest.output, command_name="readable_text"
        )

    latest.output = enhanced_output
    console.print()
    console.print(Markdown(enhanced_output))
    console.print()


async def _handle_save_flow(
    session: SessionContext,
    selected_specialist: SpecialistDefinition,
    console: Console,
    *,
    command_map: dict[str, str],
    target_specialist: SpecialistName,
    missing_cmd_label: str,
    save_status: str,
) -> None:
    """Shared two-step save flow: summarize with active specialist, then hand off to target specialist."""
    if not session.specialist_histories.get(selected_specialist.name):
        console.print("[yellow]Nothing to save yet — start a conversation with the specialist first.[/yellow]")
        return

    save_cmd = command_map.get(selected_specialist.name)
    if not save_cmd:
        console.print(f"[yellow]No {missing_cmd_label} command configured for '{selected_specialist.name}'.[/yellow]")
        return

    save_prompt = run_com_get(save_cmd, com_bin=session.settings.com_bin)
    if save_prompt.startswith("Error:"):
        console.print(f"[bold red]{escape(save_prompt)}[/bold red]")
        return

    ctx = SimpleNamespace(deps=session)
    summary_task = (
        "Summarize our conversation so far into a concise research brief: "
        "identify the single most prominently discussed entity name, key findings, "
        "related entities, themes, and open questions."
    )
    with preserve_terminal_state(), track_status(
        session, f"[bold cyan]Summarizing {selected_specialist.name} research...[/bold cyan]"
    ):
        summary_res = await execute_specialist_handoff(
            ctx,
            HandoffRequest(
                specialist=selected_specialist.name,
                task=summary_task,
                skip_readability=True,
            ),
        )

    if summary_res.output.startswith("Error:") or summary_res.output.startswith("Specialist ["):
        console.print(f"[bold red]{escape(summary_res.output)}[/bold red]")
        return

    with preserve_terminal_state(), track_status(session, save_status):
        save_res = await execute_specialist_handoff(
            ctx,
            HandoffRequest(
                specialist=target_specialist,
                command_name=save_cmd,
                task=save_prompt,
                context_summary=summary_res.output,
            ),
        )

    console.print()
    console.print(Markdown(str(save_res.output)))
    console.print()


async def handle_save_research(
    session: SessionContext,
    selected_specialist: SpecialistDefinition,
    console: Console,
) -> None:
    """
    Two-step save flow triggered by Ctrl+S:
    1. Ask the active specialist to summarize the conversation so far.
    2. Resolve `<domain>_save_research` via `com get` and hand off to
       `save_research_specialist` with the summary as context.
    """
    await _handle_save_flow(
        session,
        selected_specialist,
        console,
        command_map=CINDERBLOCK_SAVE_COMMANDS,
        target_specialist="save_research_specialist",
        missing_cmd_label="save research",
        save_status="[bold green]Saving research via save_research_specialist...[/bold green]",
    )


async def handle_save_to_notebook(
    session: SessionContext,
    selected_specialist: SpecialistDefinition,
    console: Console,
) -> None:
    """
    Two-step save flow triggered by Ctrl+Y:
    1. Ask the active specialist to summarize the conversation so far.
    2. Resolve `<domain>_save_to_notebook` via `com get` and hand off to
       `save_to_notebook_specialist` with the summary as context.
    """
    await _handle_save_flow(
        session,
        selected_specialist,
        console,
        command_map=CINDERBLOCK_SAVE_TO_NOTEBOOK_COMMANDS,
        target_specialist="save_to_notebook_specialist",
        missing_cmd_label="save to notebook",
        save_status="[bold green]Saving research to Jupyter notebook via save_to_notebook_specialist...[/bold green]",
    )


def main():
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
