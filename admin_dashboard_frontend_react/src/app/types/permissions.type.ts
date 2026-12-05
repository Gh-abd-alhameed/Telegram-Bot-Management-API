
export interface Permissions {
    id: number
    group_name: string
    display_name: string
    backend_code: string
}

export interface PaginationPermissions {
    total_count: number
    page: number
    limit: number
    total_pages: number
    items: Permissions[]
}

export interface ResponsePaginationPermissions {
    status: number
    message: string
    data: PaginationPermissions
}

export interface ResponsePermissions {
    status: number
    message: string
    data: Permissions[]
}


export interface RequestAssignPermissionRole {
    role_id: number
    permission_id: number
}

export interface ResponseDeletePermissionToRole {
    status: number
    message: string
    data: RequestAssignPermissionRole
}