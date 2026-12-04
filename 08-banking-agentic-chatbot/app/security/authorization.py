
class AuthorizationService:

    @staticmethod
    def check_permission(
        customer_id: str,
        resource_customer_id: str,
        required_scope: str,
        auth_scopes: list[str]
    ) -> bool:

        # Verify customer ownership
        if customer_id != resource_customer_id:
            return False

        # Verify permission
        if required_scope not in auth_scopes:
            return False

        return True
