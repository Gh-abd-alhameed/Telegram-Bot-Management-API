interface TelegramUser {
    id: number
    name: string
    username: string
}

interface TelegramDepartment {
    id: number
    name: string
    code: string
}

interface TelegramApiKey {
    id: number
    name: string
}

export interface TelegramBot {
    id: number
    name: string
    bot_username: string | null
    bot_type: "system" | "user" | string
    user_id: number | null
    department_id: number | null
    webhook_url: string | null
    is_active: boolean
    created_at: Date | string | null
    updated_at: Date | string | null
    is_protected: boolean

    user: TelegramUser | null
    api_key: TelegramApiKey | null
    department: TelegramDepartment | null
}

export interface AddTelegramBot {
    name: string
    bot_token: string
    department_id: number | null
    api_key_id: number | null
    is_active: boolean
    is_protected: boolean
}

export interface EditTelegramBot {
    id: number
    name: string
    is_active: boolean
    is_protected: boolean
}

interface WebhookStatus {
    url: string | null
    pending_update_count: number
    last_error_message: string | null
    last_error_date: number | null
    allowed_updates: string[]
    has_custom_certificate: boolean
}

export interface PaginationTelegramBots {
    total_count: number
    page: number
    limit: number
    total_pages: number
    items: TelegramBot[]
}

export interface ResponsePaginationTelegramBots {
    status: number
    message: string
    data: PaginationTelegramBots
}

export interface ResponseWebhookStatus {
    status: number
    message: string
    data: WebhookStatus
}

export interface ResponseTelegramBots {
    status: number
    message: string
    data: TelegramBot[]
}

export interface ResponseTelegramBot {
    status: number
    message: string
    data: TelegramBot
}

export interface ResponseDeleteTelegramBot {
    status: number
    message: string
    data: number
}