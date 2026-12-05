import type { Permissions } from "@/app/types/permissions.type"

export interface ApiKeyRole {
    id: number
    role_name: string
    role_key: string
    is_system: boolean
    is_protected: boolean
}

export interface AssignApiKeyPermission {
    api_key_role_id: number
    permission_id: number
}

export interface ApiKeyRoleWithPermissions {
    id: number
    role_name: string
    role_key: string
    applies_to: string
    is_protected: boolean
    permissions: Permissions[]
}

export interface ResponseApiKeyRoleWithPermissions {
    status: number
    message: string
    data: ApiKeyRoleWithPermissions
}

export interface RequestAddApiKeyRole {
    role_name: string
    role_key: string
    is_protected: boolean
}
export interface RequestEditApiKeyRole {
    id: number
    role_name: string
    role_key: string
    is_protected: boolean
}

export interface ResponseApiKeyRole {
    status: number
    message: string
    data: ApiKeyRole
}

export interface PaginationApiKeyRoles {
    total_count: number
    page: number
    limit: number
    total_pages: number
    items: ApiKeyRole[]
}

export interface ResponsePaginationApiKeyRoles {
    status: number
    message: string
    data: PaginationApiKeyRoles
}

export interface ResponseApiKeyRoles {
    status: number
    message: string
    data: ApiKeyRole[]
}

export interface ResponseDeleteApiKeyRole {
    status: number
    message: string
    data: number
}

export interface ResponseApiKeyRolePermissions {
    status: number
    message: string
    data: AssignApiKeyPermission
}