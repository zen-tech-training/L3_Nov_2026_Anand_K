
# Technique 1: Ruled based coordinator
def rule_based_coordinator(state):

    #user_query = state["messages"][-1].content.lower()
    #user_query = state["messages"][-1]['content']['messages'][-1].content.lower()
    user_query = state["messages"][-1]['content'].content.lower()

    if any(word in user_query for word in [
        "balance",
        "account",
        "account details",
        "account type"
    ]):
        intent = "ACCOUNT"
        agent = "accounts"

    elif any(word in user_query for word in [
        "transaction",
        "debit",
        "credit",
        "payment",
        "statement"
    ]):
        intent = "TRANSACTION"
        agent = "transactions"

    elif any(word in user_query for word in [
        "chequebook",
        "fixed deposit",
        "fd",
        "service",
        "request"
    ]):
        intent = "SERVICE"
        agent = "services"

    else:
        intent = "UNKNOWN"
        agent = "fallback"

    return {
        "intent": intent,
        "selected_agent": agent,
        "retry_count": 0,
        "execution_status": "STARTED"
    }


def route_to_agent(state):

    routes = {
        "accounts": "accounts",
        "transactions": "transactions",
        "services": "services",
        "fallback": "fallback"
    }

    return routes.get(
        state.get("selected_agent"),
        "fallback"
    )
