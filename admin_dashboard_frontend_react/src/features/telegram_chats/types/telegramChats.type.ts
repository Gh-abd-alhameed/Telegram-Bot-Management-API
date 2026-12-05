interface TelegramChatUser {
    id: number
    name: string
    username: string
}

interface TelegramChatBot {
    id: number
    name: string
    bot_username: string
}

export interface TelegramChatsType {
    id: number
    bot_id: number
    telegram_chat_id: number
    username: string | null
    first_name: string | null
    user_id: number | null
    is_active: boolean
    created_at: Date | string | null
    is_protected: boolean

    bot: TelegramChatBot | null
    user: TelegramChatUser | null
}

export interface EditTelegramChat {
    id: number
    is_active: boolean
    is_protected: boolean
}

export interface PaginationTelegramChats {
    total_count: number
    page: number
    limit: number
    total_pages: number
    items: TelegramChatsType[]
}

export interface ResponsePaginationTelegramChats {
    status: number
    message: string
    data: PaginationTelegramChats
}

export interface ResponseTelegramChats {
    status: number
    message: string
    data: TelegramChatsType[]
}

export interface ResponseTelegramChat {
    status: number
    message: string
    data: TelegramChatsType
}

export interface ResponseDeleteTelegramChat {
    status: number
    message: string
    data: number
}