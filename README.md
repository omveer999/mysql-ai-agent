# MySQL Database AI Agent

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Contributions Welcome](https://img.shields.io/badge/contributions-welcome-brightgreen.svg)](CONTRIBUTING.md)

An intelligent AI agent that allows you to query and analyze MySQL databases using natural language. The agent supports multiple LLM providers (OpenAI, Groq, Claude) and provides an interactive CLI interface.

## Features

- **Natural Language to SQL**: Convert questions into optimized SQL queries
- **Multiple LLM Providers**: Support for OpenAI, Groq, and Claude (configurable)
- **Schema Management**: Manual schema input or auto-introspection from MySQL
- **Safe Query Execution**: Only SELECT queries allowed, with validation and safety checks
- **Connection Management**: Store and manage multiple database connections securely
- **Interactive CLI**: User-friendly command-line interface
- **Query History**: Track and review past queries
- **Result Insights**: Automatic analysis and insights from query results
- **Vertical Display Mode**: MySQL-style `\G` format for better readability

## Installation

1. Clone the repository:
```bash
git clone https://github.com/omveer999/mysql-ai-agent.git
cd mysql-ai-agent
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run the application - it will prompt you to configure LLM on first run:
```bash
python main.py
```

## LLM Configuration

The application uses interactive setup - no config files needed! On first run, you'll be prompted to:
- Select LLM provider (OpenAI, Groq, or Claude)
- Choose a model
- Enter your API key

You can change LLM settings anytime using the `llm` commands (see Usage section).

## Usage

Run the interactive CLI:

```bash
python main.py
```

On first run, you'll be guided through LLM setup interactively.

### CLI Commands

- `connect` - Add a new database connection
- `connect list` - List all connections
- `connect use <name>` - Set active connection
- `schema` - Show current schema
- `schema introspect` - Auto-introspect schema from database
- `schema manual` - Load schema from manual description
- `query <question>` - Ask a natural language question
- `<question>` - Ask a question directly (without 'query' prefix)
- `history` - Show query history
- `status` - Show current status
- `llm provider <name>` - Set LLM provider (openai/groq/claude)
- `llm api-key` - Set API key for current provider (secure prompt)
- `llm model <model>` - Set model for current provider
- `llm status` - Show current LLM configuration
- `help` - Show help message
- `exit` - Exit the application

### Example CLI Session

```
mysql-agent> connect
Connection name: mydb
Host: localhost
Port: 3306
Username: root
Password: ****
Database name: orders_db
✓ Connection 'mydb' added successfully

mysql-agent> schema introspect
✓ Schema introspected successfully. Found 5 table(s).

mysql-agent> How many orders do we have?
✓ Query executed successfully
SQL: SELECT COUNT(*) as count FROM orders LIMIT 1000

Query Results
┌───────┐
│ count │
├───────┤
│  1250 │
└───────┘

Insights:
  • Found 1 record(s).
```

## Schema Format

When providing manual schema, use this format:

```
Database: order_management

Tables:
- customers (id, name, email, phone, created_at)
- orders (id, customer_id, order_date, total_amount, status)
- items (id, order_id, product_name, quantity, price)
- products (id, name, description, stock, price)

Relationships:
- orders.customer_id -> customers.id
- orders.id -> items.order_id
- items.product_name -> products.name
```

## Safety Features

- **SELECT Only**: Only SELECT queries are allowed (INSERT, UPDATE, DELETE, DROP, ALTER are blocked)
- **SQL Injection Prevention**: Query validation and sanitization
- **Automatic LIMIT**: Queries without LIMIT automatically get LIMIT 1000
- **Connection Security**: Passwords are encrypted in storage
- **Error Handling**: Comprehensive error handling and user-friendly messages

## Project Structure

```
mysql-agent/
├── src/
│   ├── agent/          # Core agent logic
│   ├── llm/            # LLM provider implementations
│   ├── database/       # Connection management
│   ├── cli/            # CLI interface
│   └── utils/          # Utilities
├── requirements.txt
├── main.py             # Entry point
├── LICENSE
├── CONTRIBUTING.md
├── SECURITY.md
└── README.md
```

## Requirements

- Python 3.8+
- MySQL 5.7+ or MySQL 8.0+
- API key for at least one LLM provider (OpenAI, Groq, or Claude)

## Contributing

Contributions are welcome! Please read our [Contributing Guide](CONTRIBUTING.md) for details on our code of conduct and the process for submitting pull requests.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Roadmap

- [ ] Support for more LLM providers
- [ ] Query optimization suggestions
- [ ] Export query results to various formats
- [ ] Web interface option
- [ ] Query templates and saved queries

## Support

- Open an issue on [GitHub Issues](https://github.com/omveer999/mysql-ai-agent/issues)
- Check existing issues and discussions

## Acknowledgments

- Built with [Rich](https://github.com/Textualize/rich) for beautiful terminal output
- Uses [mysql-connector-python](https://dev.mysql.com/doc/connector-python/en/) for database connectivity
