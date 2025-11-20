"""Result formatting utilities"""

from typing import List, Dict, Any, Optional
from rich.console import Console
from rich.table import Table
from rich import box


def format_results_as_table(
    results: List[Dict[str, Any]],
    title: Optional[str] = None,
    max_rows: int = 100
) -> str:
    """Format query results as a table string
    
    Args:
        results: List of dictionaries (rows)
        title: Optional table title
        max_rows: Maximum number of rows to display
        
    Returns:
        Formatted table string
    """
    if not results:
        return "No results found."
    
    console = Console()
    
    # Create table
    table = Table(title=title, box=box.ROUNDED, show_header=True, header_style="bold magenta")
    
    # Get column names from first row
    if results:
        columns = list(results[0].keys())
        
        # Add columns to table
        for col in columns:
            table.add_column(col, overflow="fold")
        
        # Add rows (limit to max_rows)
        for i, row in enumerate(results[:max_rows]):
            values = [str(row.get(col, '')) for col in columns]
            table.add_row(*values)
        
        if len(results) > max_rows:
            table.caption = f"Showing {max_rows} of {len(results)} rows"
    
    # Render to string
    with console.capture() as capture:
        console.print(table)
    
    return capture.get()


def format_results_as_json(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Format results as JSON-serializable list
    
    Args:
        results: List of dictionaries (rows)
        
    Returns:
        List of dictionaries with serializable values
    """
    formatted = []
    
    for row in results:
        formatted_row = {}
        for key, value in row.items():
            # Convert non-serializable types
            if hasattr(value, 'isoformat'):  # datetime objects
                formatted_row[key] = value.isoformat()
            elif hasattr(value, '__dict__'):  # Other objects
                formatted_row[key] = str(value)
            else:
                formatted_row[key] = value
        formatted.append(formatted_row)
    
    return formatted


def format_query_response(
    success: bool,
    query: str,
    results: Optional[List[Dict[str, Any]]],
    error: Optional[str],
    row_count: int
) -> Dict[str, Any]:
    """Format complete query response
    
    Args:
        success: Whether query succeeded
        query: SQL query that was executed
        results: Query results (if successful)
        error: Error message (if failed)
        row_count: Number of rows returned
        
    Returns:
        Formatted response dictionary
    """
    response = {
        'success': success,
        'query': query,
        'row_count': row_count
    }
    
    if success:
        response['results'] = format_results_as_json(results) if results else []
        response['message'] = f"Query executed successfully. {row_count} row(s) returned."
    else:
        response['error'] = error
        response['message'] = f"Query failed: {error}"
    
    return response


def format_results_vertical(
    results: List[Dict[str, Any]],
    max_rows: int = 100
) -> str:
    """Format query results in vertical format (like MySQL \G)
    
    Args:
        results: List of dictionaries (rows)
        max_rows: Maximum number of rows to display
        
    Returns:
        Formatted vertical output string
    """
    if not results:
        return "No results found."
    
    output_lines = []
    
    for i, row in enumerate(results[:max_rows], 1):
        output_lines.append(f"\n*************************** {i}. row ***************************")
        
        for key, value in row.items():
            # Format value
            if value is None:
                value_str = "NULL"
            elif isinstance(value, (int, float)):
                value_str = str(value)
            elif isinstance(value, bool):
                value_str = "1" if value else "0"
            else:
                value_str = str(value)
            
            # Calculate padding for alignment
            key_width = max(len(str(key)) for key in row.keys()) if row else 20
            output_lines.append(f"{str(key):<{key_width}}: {value_str}")
        
        if i < len(results[:max_rows]):
            output_lines.append("")
    
    if len(results) > max_rows:
        output_lines.append(f"\n... ({len(results) - max_rows} more rows)")
    
    return "\n".join(output_lines)


def should_use_vertical_format(question: str, query: str) -> bool:
    """Determine if results should be displayed in vertical format
    
    Args:
        question: Original user question
        query: Generated SQL query
        
    Returns:
        True if vertical format should be used
    """
    question_lower = question.lower()
    query_upper = query.upper()
    
    # Check for explicit \G in question
    if '\\g' in question_lower or '\\G' in question:
        return True
    
    # Check if query is showing table entries (SELECT * FROM table)
    # or queries that typically benefit from vertical display
    if 'SELECT' in query_upper:
        # SELECT * FROM table (showing all columns)
        if 'SELECT *' in query_upper or 'SELECT `*`' in query_upper:
            return True
        
        # Queries that show entries/rows
        entry_keywords = ['show entries', 'show rows', 'list entries', 'display entries',
                         'show all', 'list all', 'display all', 'show data', 'show records']
        if any(keyword in question_lower for keyword in entry_keywords):
            return True
    
    return False


def format_insights(results: List[Dict[str, Any]], query: str) -> List[str]:
    """Generate insights from query results
    
    Args:
        results: Query results
        query: SQL query that was executed
        
    Returns:
        List of insight strings
    """
    insights = []
    
    if not results:
        insights.append("No data found matching the query criteria.")
        return insights
    
    row_count = len(results)
    insights.append(f"Found {row_count} record(s).")
    
    # Analyze numeric columns
    if results:
        numeric_columns = []
        for key, value in results[0].items():
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                numeric_columns.append(key)
        
        if numeric_columns:
            for col in numeric_columns:
                values = [row[col] for row in results if row[col] is not None]
                if values:
                    avg = sum(values) / len(values)
                    max_val = max(values)
                    min_val = min(values)
                    insights.append(
                        f"{col}: avg={avg:.2f}, min={min_val}, max={max_val}"
                    )
    
    return insights

