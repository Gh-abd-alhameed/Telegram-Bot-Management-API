

export interface Window {
    days: number
    start: string
    end: number
}
export interface KPIUsers {
    total: number
    active: number
    inactive: number
    active_pct: number
    headquarters: number
}
export interface KPITelegramBots {
    total: number
    active: number
    inactive: number
    active_pct: number
}
export interface KPITelegramChats {
    total: number
    active: number
    inactive: number
    active_pct: number
}
export interface KPIApiKeys {
    total: number
    active: number
    inactive: number
    active_pct: number
}
export interface KPIAIServers {
    total: number
    active: number
    inactive: number
    active_pct: number
}
export interface KPIAIModels {
    total: number
    enabled: number
    disabled: number
    enabled_pct: number
}
export interface KPIDatasets {
    documents: number
    chunks: number
    chunks_per_document: number
    indexed: number

}

export interface KPIs {
    users: KPIUsers
    telegram_bots: KPITelegramBots
    telegram_chats: KPITelegramChats
    api_keys: KPIApiKeys
    ai_servers: KPIAIServers
    ai_models: KPIAIModels
    datasets: KPIDatasets
}

export interface Breakdowns {
    users_by_layer: Record<string, number>
    users_by_scope: Record<string, number | string>[]
    bots_by_department: Record<string, number | string>[]
    datasets_by_source_type: Record<string, number>
    datasets_by_status: Record<string, number>
    servers_by_provider: Record<string, number>
    models_by_capability: Record<string, number>
    models_by_owner: Record<string, number>
}


export interface TrendItem {
    date: string
    count: number
}


export interface Trends {
    telegram_bots: TrendItem[]
    api_keys: TrendItem[]
}

export interface Recent {
    last_bot_registered_at: string | null
    last_api_key_created_at: string | null
}
export interface Alert {
    code: string
    severity: string
    count: number
}

export interface DashboardData {
    schema_version: number
    generated_at: string
    scope: string
    window: Window
    kpis: KPIs
    breakdowns: Breakdowns
    trends: Trends
    recent: Recent
    alerts: Alert[]
}


export interface DashboardResponse {
    status: number
    message: string
    data: DashboardData
}