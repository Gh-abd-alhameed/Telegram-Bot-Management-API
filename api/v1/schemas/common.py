"""The schemas that both panels share.

The dashboard and the end-user panel are two separate surfaces, but they
describe the same concepts: a scope, a role, an account, a token pair and
the standard response envelope. Those definitions live here so that the two
surfaces cannot drift apart.

Each panel keeps the schemas that belong to it alone - its own request
bodies for example - in its own module.
"""

from pydantic import BaseModel, ConfigDict, Field
import enum

class LimitOptions(int, enum.Enum):
    TEN = 10
    TWENTY_FIVE = 25
    FIFTY = 50

class ScopeInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    code: str


class RoleInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role_name: str
    role_key: str
    # Which panel the role may be used in. It is `None` for a role that
    # was never given a panel.
    applies_to: str | None = None


class DepartmentInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    code: str


class UserInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    username: str
    email: str
    scope: ScopeInfo | None = None
    department: DepartmentInfo | None = None
    roles: list[RoleInfo] = []
    is_headquarter: bool
    is_active: bool


class AdminInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    username: str
    email: str
    scope: ScopeInfo | None = None
    roles: list[RoleInfo] = []
    is_headquarter: bool
    is_active: bool


class RefreshRequest(BaseModel):
    """The body of a refresh or a logout call.

    The refresh token is the credential of the call, so it travels in the
    body and not in a header.
    """

    refresh_token: str = Field(
        min_length=10,
        max_length=255,
        description=(
            "The refresh token that was handed out together with the "
            "access token."
        ),
        examples=["0Yq3b1t8Pq2rXk9wLmZs7Dv4Nc6Ha8Jf"],
    )


class LogoutRequest(BaseModel):
    """The body of a logout call."""

    refresh_token: str = Field(
        min_length=10,
        max_length=255,
        description=(
            "The refresh token of the session that is being closed."
        ),
        examples=["0Yq3b1t8Pq2rXk9wLmZs7Dv4Nc6Ha8Jf"],
    )


class TokenPair(BaseModel):
    """The credentials a client keeps after a login or a refresh."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(
        description="The lifetime of the access token in seconds.",
        examples=[2592000],
    )


class PermissionInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    group_name: str
    display_name: str
    backend_code: str


class PaginationPermissions(BaseModel):
    total_count: int
    page: int
    limit: int
    total_pages: int
    items: list[PermissionInfo] = []


class ResponsePermission(BaseModel):
    status: int
    message: str
    data: (
        PermissionInfo
        | list[PermissionInfo]
        | PaginationPermissions
        | int
        | None
    ) = None


class RoleWithPermissions(BaseModel):
    """A role together with the permissions it grants."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    role_name: str
    role_key: str
    applies_to: str | None = None
    permissions: list[PermissionInfo] = []


class PaginationRoles(BaseModel):
    total_count: int
    page: int
    limit: int
    total_pages: int
    items: list[RoleWithPermissions] = []


class ResponseRole(BaseModel):
    status: int
    message: str
    data: (
        RoleWithPermissions
        | list[RoleWithPermissions]
        | PaginationRoles
        | int
        | None
    ) = None
