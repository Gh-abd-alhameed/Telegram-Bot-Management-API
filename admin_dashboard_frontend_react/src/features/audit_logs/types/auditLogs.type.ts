


export interface AuditLogEntry {
    id: number
    actor_type: string | null
    actor_id: number | null
    action: string
    target_resource: string | null
    target_id: number | null
    changes: any
    ip_address: string | null
    user_agent: string | null
    status_code: number | null
    created_at: Date | string | null
}

export interface PaginationAuditLogs {
    total_count: number
    page: number
    limit: number
    total_pages: number
    items: AuditLogEntry[]
}

export interface ResponsePaginationAuditLogs {
    status: number
    message: string
    data: PaginationAuditLogs
}

export interface ResponseAuditLogs {
    status: number
    message: string
    data: AuditLogEntry[]
}

