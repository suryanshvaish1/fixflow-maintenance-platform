
import os
import json
import urllib.request
import urllib.error
import urllib.parse

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

mcp = FastMCP("FixFlow Maintenance")


# =====================================
# FixFlow API Configuration
# =====================================

API_BASE_URL = os.getenv(
    "FIXFLOW_API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


def call_fixflow_api(
    method: str,
    endpoint: str,
    data: dict = None
):
    """
    Send HTTP requests to the FixFlow application.
    """

    url = f"{API_BASE_URL}{endpoint}"

    headers = {
        "Content-Type": "application/json"
    }

    body = None

    if data is not None:
        body = json.dumps(data).encode("utf-8")

    request = urllib.request.Request(
        url=url,
        data=body,
        headers=headers,
        method=method
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=30
        ) as response:

            result = response.read().decode("utf-8")

            return json.loads(result) if result else {}

    except urllib.error.HTTPError as error:

        error_message = error.read().decode("utf-8")

        raise RuntimeError(
            f"FixFlow API error ({error.code}): {error_message}"
        )

    except urllib.error.URLError as error:

        raise RuntimeError(
            f"Unable to connect to FixFlow: {error.reason}"
        )

    except TimeoutError:

        raise RuntimeError(
            "FixFlow API request timed out."
        )


# =====================================
# Create Work Order
# =====================================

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
    Create a maintenance work order in FixFlow.

    Required:
    - property_name
    - title
    - description

    Optional:
    - unit
    - requester
    - priority
    - assignee
    - due_date
    """

    return call_fixflow_api(
        "POST",
        "/api/work-orders",
        {
            "property_name": property_name,
            "title": title,
            "description": description,
            "unit": unit,
            "requester": requester,
            "priority": priority,
            "assignee": assignee,
            "due_date": due_date
        }
    )


# =====================================
# List Work Orders
# =====================================

@mcp.tool()
def list_work_orders(
    status: str = "",
    limit: int = 50
):
    """
    Retrieve maintenance work orders.

    Optionally filter by status.
    """

    query = urllib.parse.urlencode({
        "status": status,
        "limit": limit
    })

    return call_fixflow_api(
        "GET",
        f"/api/work-orders?{query}"
    )


# =====================================
# Update Work Order
# =====================================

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

    Only non-empty fields are updated.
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

    if not fields:
        raise ValueError(
            "Please provide at least one field to update."
        )

    return call_fixflow_api(
        "PATCH",
        f"/api/work-orders/{order_id}",
        fields
    )


# =====================================
# Start MCP Server
# =====================================

if __name__ == "__main__":

    mcp.run(
        transport="stdio"
    )
