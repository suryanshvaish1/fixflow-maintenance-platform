from dotenv import load_dotenv

from mcp.server.fastmcp import FastMCP

from db import (
    init_db,
    create_work_order as db_create,
    list_work_orders as db_list,
    update_work_order as db_update
)

load_dotenv()

init_db()

mcp = FastMCP("FixFlow Maintenance")


@mcp.tool()
def create_work_order(
    property_name: str,
    title: str,
    description: str,
    unit: str = "",
    requester: str = "",
    priority: str = "Medium",
    assignee: str = "",
    due_date: str = ""
):

    """
    Create a maintenance work order.

    Required:
    property_name
    title
    description
    """

    return db_create({
        "property_name": property_name,
        "title": title,
        "description": description,
        "unit": unit,
        "requester": requester,
        "priority": priority,
        "assignee": assignee,
        "due_date": due_date
    })


@mcp.tool()
def list_work_orders(
    status: str = "",
    limit: int = 50
):

    """
    Retrieve maintenance work orders.
    Optionally filter by status.
    """

    return db_list(
        status or None,
        limit
    )


@mcp.tool()
def update_work_order(
    order_id: int,
    status: str = "",
    assignee: str = "",
    priority: str = "",
    due_date: str = ""
):

    """
    Update an existing maintenance work order.
    """

    fields = {
        key: value
        for key, value in {
            "status": status,
            "assignee": assignee,
            "priority": priority,
            "due_date": due_date
        }.items()
        if value != ""
    }

    return db_update(
        order_id,
        **fields
    )


if __name__ == "__main__":

    mcp.run(
        transport="stdio"
    )