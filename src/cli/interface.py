"""CLI interactive interface"""

import sys
import os
from typing import Optional
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm, IntPrompt
from rich.table import Table
from rich import box
from getpass import getpass

from ..agent.core import MySQLAgent
from ..llm.factory import create_llm_client_direct


class CLIInterface:
    """Interactive command-line interface"""
    
    def __init__(self):
        """Initialize CLI interface"""
        self.console = Console()
        
        # Try to load existing LLM config, otherwise setup interactively
        llm_client = self._load_or_setup_llm()
        
        self.agent = MySQLAgent(llm_client)
    
    def _load_or_setup_llm(self):
        """Load existing LLM config or setup interactively"""
        from ..database.config_storage import ConfigStorage
        from ..llm.factory import create_llm_client_direct
        
        config_storage = ConfigStorage()
        
        # Check if LLM is already configured
        llm_config = config_storage.get_llm_config()
        
        if llm_config:
            # LLM already configured, load it
            try:
                llm_client = create_llm_client_direct(
                    llm_config['provider'],
                    llm_config['api_key'],
                    llm_config['model']
                )
                
                # Show configuration message
                self.console.print(Panel.fit(
                    f"[bold green]LLM Already Configured[/bold green]\n"
                    f"Provider: [cyan]{llm_config['provider'].upper()}[/cyan]\n"
                    f"Model: [cyan]{llm_config['model']}[/cyan]\n"
                    f"Use 'llm provider' to change settings",
                    border_style="green"
                ))
                
                return llm_client
            except Exception as e:
                self.console.print(f"[yellow]Failed to load saved LLM config: {str(e)}[/yellow]")
                self.console.print("[yellow]Setting up LLM configuration...[/yellow]\n")
                # Fall through to interactive setup
        
        # No config found or failed to load, setup interactively
        return self._setup_llm_interactive()
    
    def _setup_llm_interactive(self):
        """Interactive LLM setup"""
        self.console.print(Panel.fit(
            "[bold cyan]MySQL Database AI Agent - LLM Setup[/bold cyan]\n"
            "Let's configure your LLM provider!",
            border_style="cyan"
        ))
        
        # Show provider options
        self.console.print("\n[bold]Available LLM Providers:[/bold]\n")
        
        providers_info = [
            {
                "name": "1. OpenAI",
                "description": "GPT-4, GPT-3.5-turbo - High quality, reliable",
                "models": ["gpt-4", "gpt-4-turbo", "gpt-3.5-turbo"],
                "example_key": "sk-...",
                "url": "https://platform.openai.com/api-keys"
            },
            {
                "name": "2. Groq",
                "description": "Llama models - Fast and free tier available",
                "models": ["llama-3.3-70b-versatile", "llama3-70b-8192", "llama3-8b-8192"],
                "example_key": "gsk_...",
                "url": "https://console.groq.com/keys"
            },
            {
                "name": "3. Claude (Anthropic)",
                "description": "Claude models - Excellent reasoning",
                "models": ["claude-3-opus-20240229", "claude-3-sonnet-20240229", "claude-3-haiku-20240307"],
                "example_key": "sk-ant-...",
                "url": "https://console.anthropic.com/settings/keys"
            }
        ]
        
        for provider in providers_info:
            self.console.print(f"  [cyan]{provider['name']}[/cyan]")
            self.console.print(f"    {provider['description']}")
            self.console.print(f"    Models: {', '.join(provider['models'])}")
            self.console.print(f"    API Key format: {provider['example_key']}")
            self.console.print(f"    Get key: {provider['url']}\n")
        
        # Get provider choice
        while True:
            choice = Prompt.ask(
                "\n[bold]Select provider[/bold]",
                choices=["1", "2", "3", "openai", "groq", "claude"],
                default="1"
            )
            
            if choice == "1" or choice.lower() == "openai":
                provider = "openai"
                default_model = "gpt-4"
                models = ["gpt-4", "gpt-4-turbo", "gpt-3.5-turbo", "gpt-4o"]
                break
            elif choice == "2" or choice.lower() == "groq":
                provider = "groq"
                default_model = "llama-3.3-70b-versatile"
                models = ["llama-3.3-70b-versatile", "llama3-70b-8192", "llama3-8b-8192", "mixtral-8x7b-32768"]
                break
            elif choice == "3" or choice.lower() == "claude":
                provider = "claude"
                default_model = "claude-3-opus-20240229"
                models = ["claude-3-opus-20240229", "claude-3-sonnet-20240229", "claude-3-haiku-20240307"]
                break
            else:
                self.console.print("[red]Invalid choice. Please select 1, 2, or 3[/red]")
        
        # Show model options with descriptions
        self.console.print(f"\n[bold]Available models for {provider.upper()}:[/bold]\n")
        
        model_descriptions = {
            "openai": {
                "gpt-4": "Most capable model, best for complex queries",
                "gpt-4-turbo": "Faster GPT-4 variant",
                "gpt-3.5-turbo": "Fast and cost-effective",
                "gpt-4o": "Latest optimized model"
            },
            "groq": {
                "llama-3.3-70b-versatile": "Latest Llama 3.3, best quality (recommended)",
                "llama3-70b-8192": "Llama 3 70B, high quality",
                "llama3-8b-8192": "Llama 3 8B, faster and cheaper",
                "mixtral-8x7b-32768": "Mixtral model, good balance"
            },
            "claude": {
                "claude-3-opus-20240229": "Most capable, best reasoning (recommended)",
                "claude-3-sonnet-20240229": "Balanced performance and speed",
                "claude-3-haiku-20240307": "Fastest and most cost-effective"
            }
        }
        
        desc = model_descriptions.get(provider, {})
        for i, model in enumerate(models, 1):
            description = desc.get(model, "")
            if description:
                self.console.print(f"  {i}. [cyan]{model}[/cyan] - {description}")
            else:
                self.console.print(f"  {i}. [cyan]{model}[/cyan]")
        
        # Get model choice
        model_choice = Prompt.ask(
            f"\n[bold]Select model[/bold] (1-{len(models)}) or press Enter for default ([cyan]{default_model}[/cyan])",
            default=""
        )
        
        if model_choice and model_choice.isdigit():
            model_idx = int(model_choice) - 1
            if 0 <= model_idx < len(models):
                selected_model = models[model_idx]
            else:
                self.console.print(f"[yellow]Invalid choice, using default: {default_model}[/yellow]")
                selected_model = default_model
        else:
            selected_model = default_model
        
        # Get API key
        self.console.print(f"\n[bold]API Key Setup:[/bold]")
        self.console.print(f"Get your {provider.upper()} API key from:")
        if provider == "openai":
            self.console.print("  https://platform.openai.com/api-keys")
        elif provider == "groq":
            self.console.print("  https://console.groq.com/keys")
        else:
            self.console.print("  https://console.anthropic.com/settings/keys")
        
        api_key = Prompt.ask(f"\nEnter your {provider.upper()} API key", password=True)
        
        if not api_key:
            self.console.print("[red]API key is required. Exiting...[/red]")
            sys.exit(1)
        
        # Create LLM client
        try:
            llm_client = create_llm_client_direct(provider, api_key, selected_model)
            
            # Save configuration to database
            from ..database.config_storage import ConfigStorage
            config_storage = ConfigStorage()
            config_storage.save_llm_config(provider, api_key, selected_model)
            
            self.console.print(f"\n[green]✓ LLM configured successfully![/green]")
            self.console.print(f"  Provider: [cyan]{provider.upper()}[/cyan]")
            self.console.print(f"  Model: [cyan]{selected_model}[/cyan]")
            self.console.print(f"  [dim]Configuration saved for future sessions[/dim]")
            self.console.print(f"\n[yellow]Note: You can change LLM settings anytime using 'llm provider' command[/yellow]\n")
            return llm_client
        except Exception as e:
            self.console.print(f"[red]Failed to initialize LLM: {str(e)}[/red]")
            self.console.print("[yellow]Please check your API key and try again.[/yellow]")
            sys.exit(1)
    
    def run(self):
        """Run the CLI interface"""
        self.console.print(Panel.fit(
            "[bold cyan]MySQL Database AI Agent[/bold cyan]\n"
            "Type 'help' for available commands or 'exit' to quit.",
            border_style="cyan"
        ))
        
        while True:
            try:
                command = Prompt.ask("\n[bold green]mysql-agent[/bold green]").strip()
                
                if not command:
                    continue
                
                if command.lower() == 'exit' or command.lower() == 'quit':
                    self.console.print("[yellow]Goodbye![/yellow]")
                    break
                
                elif command.lower() == 'help':
                    self._show_help()
                
                elif command.lower().startswith('connect'):
                    self._handle_connect(command)
                
                elif command.lower().startswith('schema'):
                    self._handle_schema(command)
                
                elif command.lower().startswith('query'):
                    self._handle_query(command)
                
                elif command.lower() == 'history':
                    self._show_history()
                
                elif command.lower() == 'connections':
                    self._list_connections()
                
                elif command.lower() == 'status':
                    self._show_status()
                
                elif command.lower().startswith('llm'):
                    self._handle_llm(command)
                
                else:
                    # Treat as a query if it doesn't match any command
                    self._handle_query_direct(command)
                    
            except KeyboardInterrupt:
                self.console.print("\n[yellow]Interrupted. Type 'exit' to quit.[/yellow]")
            except EOFError:
                self.console.print("\n[yellow]Goodbye![/yellow]")
                break
            except Exception as e:
                self.console.print(f"[red]Error: {str(e)}[/red]")
    
    def _show_help(self):
        """Show help message"""
        help_text = """
[bold]Available Commands:[/bold]

  [cyan]connect[/cyan]              - Add a new database connection
  [cyan]connect list[/cyan]         - List all connections
  [cyan]connect use <name>[/cyan]   - Set active connection
  [cyan]connections[/cyan]          - List all connections (alias)
  
  [cyan]schema[/cyan]               - Show current schema
  [cyan]schema introspect[/cyan]    - Auto-introspect schema from database
  [cyan]schema manual[/cyan]        - Load schema from manual description
  
  [cyan]query <question>[/cyan]     - Ask a natural language question
  [cyan]<question>[/cyan]           - Ask a question directly (without 'query')
  
  [cyan]history[/cyan]              - Show query history
  [cyan]status[/cyan]               - Show current status
  [cyan]llm provider <name>[/cyan]  - Set LLM provider (openai/groq/claude)
  [cyan]llm api-key[/cyan]           - Set API key for current provider (secure prompt)
  [cyan]llm model <model>[/cyan]    - Set model for current provider
  [cyan]llm status[/cyan]            - Show current LLM configuration
  [cyan]help[/cyan]                 - Show this help message
  [cyan]exit[/cyan]                 - Exit the application
        """
        self.console.print(Panel(help_text, title="Help", border_style="blue"))
    
    def _handle_connect(self, command: str):
        """Handle connect command"""
        parts = command.split()
        
        if len(parts) == 1:
            # Add new connection
            self._add_connection()
        elif len(parts) == 2 and parts[1].lower() == 'list':
            self._list_connections()
        elif len(parts) == 3 and parts[1].lower() == 'use':
            name = parts[2]
            success, message = self.agent.set_active_connection(name)
            if success:
                self.console.print(f"[green]{message}[/green]")
            else:
                self.console.print(f"[red]{message}[/red]")
        else:
            self.console.print("[red]Invalid connect command. Use 'connect', 'connect list', or 'connect use <name>'[/red]")
    
    def _add_connection(self):
        """Add a new database connection interactively"""
        self.console.print("\n[bold]Add New Database Connection[/bold]")
        
        name = Prompt.ask("Connection name")
        host = Prompt.ask("Host", default="localhost")
        port = Prompt.ask("Port", default="3306")
        try:
            port = int(port)
        except ValueError:
            self.console.print("[red]Invalid port number[/red]")
            return
        
        user = Prompt.ask("Username")
        password = getpass("Password: ")
        database = Prompt.ask("Database name")
        
        success, message = self.agent.add_connection(name, host, port, user, password, database)
        
        if success:
            self.console.print(f"[green]{message}[/green]")
            if Confirm.ask("Set as active connection?"):
                self.agent.set_active_connection(name)
                self.console.print(f"[green]Active connection set to '{name}'[/green]")
        else:
            self.console.print(f"[red]{message}[/red]")
    
    def _list_connections(self):
        """List all connections"""
        connections = self.agent.list_connections()
        
        if not connections:
            self.console.print("[yellow]No connections found.[/yellow]")
            return
        
        table = Table(title="Database Connections", box=box.ROUNDED, show_header=True)
        table.add_column("ID", style="cyan")
        table.add_column("Name", style="green")
        table.add_column("Host", style="yellow")
        table.add_column("Port", style="yellow")
        table.add_column("User", style="magenta")
        table.add_column("Database", style="blue")
        
        current = self.agent.connection_manager.get_current_connection_name()
        
        for conn in connections:
            name = conn['name']
            if name == current:
                name = f"{name} [bold green](active)[/bold green]"
            table.add_row(
                str(conn['id']),
                name,
                conn['host'],
                str(conn['port']),
                conn['user'],
                conn['database']
            )
        
        self.console.print(table)
    
    def _handle_schema(self, command: str):
        """Handle schema command"""
        parts = command.split()
        
        if len(parts) == 1:
            # Show current schema
            schema = self.agent.get_schema()
            if not schema or not schema.get('tables'):
                self.console.print("[yellow]No schema loaded.[/yellow]")
            else:
                schema_text = self.agent.schema_manager.get_schema_context_for_llm()
                self.console.print(Panel(schema_text, title="Current Schema", border_style="green"))
        
        elif len(parts) == 2 and parts[1].lower() == 'introspect':
            # Auto-introspect
            self.console.print("[yellow]Introspecting schema...[/yellow]")
            success, message = self.agent.load_schema_introspect()
            if success:
                self.console.print(f"[green]{message}[/green]")
            else:
                self.console.print(f"[red]{message}[/red]")
        
        elif len(parts) == 2 and parts[1].lower() == 'manual':
            # Manual schema input
            self.console.print("[yellow]Enter schema description (end with 'END' on a new line):[/yellow]")
            lines = []
            while True:
                line = input()
                if line.strip().upper() == 'END':
                    break
                lines.append(line)
            
            schema_text = '\n'.join(lines)
            success, message = self.agent.load_schema_manual(schema_text)
            if success:
                self.console.print(f"[green]{message}[/green]")
            else:
                self.console.print(f"[red]{message}[/red]")
        else:
            self.console.print("[red]Invalid schema command. Use 'schema', 'schema introspect', or 'schema manual'[/red]")
    
    def _handle_query(self, command: str):
        """Handle query command"""
        parts = command.split(' ', 1)
        if len(parts) < 2:
            self.console.print("[red]Please provide a question. Usage: query <your question>[/red]")
            return
        
        question = parts[1]
        self._execute_query(question)
    
    def _handle_query_direct(self, question: str):
        """Handle direct query (without 'query' prefix)"""
        self._execute_query(question)
    
    def _execute_query(self, question: str):
        """Execute a natural language query"""
        self.console.print(f"[yellow]Processing: {question}[/yellow]")
        
        response = self.agent.query(question)
        
        if response['success']:
            # Check if this is a schema introspection response
            if response.get('query') == 'SCHEMA_INTROSPECTION' and 'schema' in response:
                self.console.print(f"[green]✓ {response['message']}[/green]\n")
                from rich.panel import Panel
                self.console.print(Panel(response['schema'], title="Database Schema", border_style="green"))
                return
            
            self.console.print(f"[green]✓ Query executed successfully[/green]")
            self.console.print(f"[dim]SQL: {response['query']}[/dim]\n")
            
            if response['results']:
                # Check if vertical format should be used
                use_vertical = response.get('use_vertical', False)
                
                if use_vertical:
                    # Display in vertical format (like MySQL \G)
                    from ..utils.formatters import format_results_vertical
                    vertical_output = format_results_vertical(response['results'])
                    self.console.print(vertical_output)
                else:
                    # Display in horizontal table format
                    from rich.table import Table
                    from rich import box
                    
                    table = Table(title="Query Results", box=box.ROUNDED, show_header=True, header_style="bold magenta")
                    
                    # Get column names from first row
                    if response['results']:
                        columns = list(response['results'][0].keys())
                        
                        # Add columns to table
                        for col in columns:
                            table.add_column(col, overflow="fold")
                        
                        # Add rows
                        for row in response['results']:
                            values = [str(row.get(col, '')) for col in columns]
                            table.add_row(*values)
                    
                    self.console.print(table)
                
                if 'insights' in response:
                    self.console.print("\n[bold]Insights:[/bold]")
                    for insight in response['insights']:
                        self.console.print(f"  • {insight}")
            else:
                self.console.print("[yellow]No results returned.[/yellow]")
        else:
            self.console.print(f"[red]✗ Query failed: {response.get('error', 'Unknown error')}[/red]")
    
    def _show_history(self):
        """Show query history"""
        history = self.agent.get_query_history(limit=20)
        
        if not history:
            self.console.print("[yellow]No query history.[/yellow]")
            return
        
        table = Table(title="Query History", box=box.ROUNDED, show_header=True)
        table.add_column("Question", style="cyan", overflow="fold")
        table.add_column("Query", style="yellow", overflow="fold")
        table.add_column("Status", style="green")
        table.add_column("Rows", style="magenta")
        table.add_column("Time", style="dim")
        
        for entry in history[-10:]:  # Show last 10
            status = "[green]✓[/green]" if entry['success'] else "[red]✗[/red]"
            table.add_row(
                entry['question'][:50] + "..." if len(entry['question']) > 50 else entry['question'],
                entry['query'][:50] + "..." if len(entry['query']) > 50 else entry['query'],
                status,
                str(entry['row_count']),
                entry['timestamp'][:19] if 'timestamp' in entry else "N/A"
            )
        
        self.console.print(table)
    
    def _show_status(self):
        """Show current status"""
        current_conn = self.agent.connection_manager.get_current_connection_name()
        schema = self.agent.get_schema()
        has_schema = schema and schema.get('tables')
        llm_info = self.agent.get_llm_info()
        
        status_text = f"""
[bold]Current Status:[/bold]

  Active Connection: [cyan]{current_conn if current_conn else 'None'}[/cyan]
  Schema Loaded: [cyan]{'Yes' if has_schema else 'No'}[/cyan]
  Tables: [cyan]{len(schema.get('tables', {})) if has_schema else 0}[/cyan]
  Query History: [cyan]{len(self.agent.query_history)}[/cyan] queries
  LLM Provider: [cyan]{llm_info['provider'].upper()}[/cyan] ({llm_info['model']})
        """
        
        self.console.print(Panel(status_text, title="Status", border_style="blue"))
    
    def _handle_llm(self, command: str):
        """Handle LLM configuration commands"""
        parts = command.split()
        
        if len(parts) < 2:
            self.console.print("[red]Invalid LLM command. Use 'llm provider', 'llm api-key', 'llm model', or 'llm status'[/red]")
            return
        
        subcommand = parts[1].lower()
        
        if subcommand == 'status':
            llm_info = self.agent.get_llm_info()
            self.console.print(f"\n[bold]LLM Configuration:[/bold]")
            self.console.print(f"  Provider: [cyan]{llm_info['provider'].upper()}[/cyan]")
            self.console.print(f"  Model: [cyan]{llm_info['model']}[/cyan]")
            self.console.print(f"  Status: [green]{llm_info['status']}[/green]")
        
        elif subcommand == 'provider':
            if len(parts) < 3:
                self.console.print("[red]Please specify provider: 'llm provider <openai|groq|claude>'[/red]")
                return
            
            provider = parts[2].lower()
            if provider not in ['openai', 'groq', 'claude']:
                self.console.print("[red]Invalid provider. Use: openai, groq, or claude[/red]")
                return
            
            # Get API key
            api_key = Prompt.ask(f"Enter {provider.upper()} API key", password=True)
            if not api_key:
                self.console.print("[red]API key is required[/red]")
                return
            
            # Optional model selection
            model = Prompt.ask(f"Enter model name (press Enter for default)", default="")
            model = None if not model else model
            
            success, message = self.agent.set_llm_provider(provider, api_key, model)
            if success:
                # Save to database
                from ..database.config_storage import ConfigStorage
                config_storage = ConfigStorage()
                llm_info = self.agent.get_llm_info()
                config_storage.save_llm_config(provider, api_key, model or llm_info.get('model', ''))
                self.console.print(f"[green]{message}[/green]")
                self.console.print(f"[dim]Configuration saved for future sessions[/dim]")
            else:
                self.console.print(f"[red]{message}[/red]")
        
        elif subcommand == 'api-key':
            llm_info = self.agent.get_llm_info()
            current_provider = llm_info['provider']
            current_model = llm_info['model']
            
            # Prompt for API key securely
            api_key = Prompt.ask(f"Enter {current_provider.upper()} API key", password=True)
            if not api_key:
                self.console.print("[red]API key is required[/red]")
                return
            
            success, message = self.agent.set_llm_provider(current_provider, api_key, current_model)
            if success:
                # Save to database
                from ..database.config_storage import ConfigStorage
                config_storage = ConfigStorage()
                config_storage.save_llm_config(current_provider, api_key, current_model)
                self.console.print(f"[green]API key updated for {current_provider.upper()}[/green]")
                self.console.print(f"[dim]Configuration saved for future sessions[/dim]")
            else:
                self.console.print(f"[red]{message}[/red]")
        
        elif subcommand == 'model':
            if len(parts) < 3:
                self.console.print("[red]Please provide model name: 'llm model <model-name>'[/red]")
                return
            
            model = parts[2]
            llm_info = self.agent.get_llm_info()
            current_provider = llm_info['provider']
            
            # Need to get API key - prompt user
            self.console.print(f"[yellow]To change model, API key for {current_provider.upper()} is required[/yellow]")
            api_key = Prompt.ask(f"Enter {current_provider.upper()} API key", password=True)
            if not api_key:
                self.console.print("[red]API key is required[/red]")
                return
            
            success, message = self.agent.set_llm_provider(current_provider, api_key, model)
            if success:
                # Save to database
                from ..database.config_storage import ConfigStorage
                config_storage = ConfigStorage()
                config_storage.save_llm_config(current_provider, api_key, model)
                self.console.print(f"[green]Model changed to {model}[/green]")
                self.console.print(f"[dim]Configuration saved for future sessions[/dim]")
            else:
                self.console.print(f"[red]{message}[/red]")
        
        else:
            self.console.print("[red]Invalid LLM command. Use 'llm provider', 'llm api-key', 'llm model', or 'llm status'[/red]")

