import type { EditTelegramChat, ResponseDeleteTelegramChat, ResponsePaginationTelegramChats, ResponseTelegramChat } from "@/features/telegram_chats";
import { ENDPOINTS } from "@/services/endpoints";

export const fetchTelegramChatsApi = async (page: number = 1, limit: number = 10, token: string): Promise<ResponsePaginationTelegramChats> => {
    try {
        const response = await fetch(ENDPOINTS.TELEGRAM_CHATS.ALL + `?page=${page}&limit=${limit}`, {
            method: "GET",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            }
        })
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            console.log(errorData)
            const error = new Error() as any;
            error.status = response.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""
            throw error
        }
        return response.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}

export const fetchTelegramChatApi = async (id: number, token: string): Promise<ResponseTelegramChat> => {
    try {
        const response = await fetch(ENDPOINTS.TELEGRAM_CHATS.ALL + `/${id}`, {
            method: "GET",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            }
        })
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            console.log(errorData)
            const error = new Error() as any;
            error.status = response.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""
            throw error
        }
        return response.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}

export const editTelegramChatApi = async (data: EditTelegramChat, token: string): Promise<ResponseTelegramChat> => {
    try {
        const response = await fetch(ENDPOINTS.TELEGRAM_CHATS.ALL, {
            method: "PATCH",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            },
            body: JSON.stringify(data)
        })
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            const error = new Error() as any;
            error.status = response.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""
            throw error
        }
        return response.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}

export const deleteTelegramChatApi = async (id: number, token: string): Promise<ResponseDeleteTelegramChat> => {
    try {
        const response = await fetch(ENDPOINTS.TELEGRAM_CHATS.ALL + `/${id}`, {
            method: "DELETE",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            },
        })
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            const error = new Error() as any;
            error.status = response.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""
            throw error
        }
        return response.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}