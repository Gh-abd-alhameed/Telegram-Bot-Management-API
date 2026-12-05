import type { Permissions } from "@/app/types/permissions.type"

export interface RoleType {
    id: number
    role_name: string
    role_key: string
    applies_to: string
    is_protected: boolean
}




export interface RoleWithPermissions {
    id: number
    role_name: string
    role_key: string
    applies_to: string
    is_protected: boolean
    permissions: Permissions[]
}
export interface ResponseRoleWithPermissions {
    status: number
    message: string
    data: RoleWithPermissions
}

export interface RequestRole {
    role_name: string
    role_key: string
    applies_to: string
    is_protected: boolean
}

export interface ResponseRole {
    status: number
    message: string
    data: RoleType
}

export interface PaginationRoles {
    total_count: number
    page: number
    limit: number
    total_pages: number
    items: RoleType[]
}

export interface ResponsePaginationRoles {
    status: number
    message: string
    data: PaginationRoles
}

export interface ResponseRoles {
    status: number
    message: string
    data: RoleType[]
}

export interface ResponseDeleteRole {
    status: number
    message: string
    data: number
}


