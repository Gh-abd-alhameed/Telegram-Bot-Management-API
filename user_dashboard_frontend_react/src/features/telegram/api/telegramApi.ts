import type { AddTelegramBot, EditTelegramBot, ResponseDeleteTelegramBot, ResponsePaginationTelegramBots, ResponseTelegramBot, ResponseWebhookStatus } from "@/features/telegram";
import { ENDPOINTS } from "@/services/endpoints";


export const fetchTelegramBotsApi = async (page: number = 1, limit: number = 10, token: string): Promise<ResponsePaginationTelegramBots> => {
    try {
        const response = await fetch(ENDPOINTS.TELEGRAM_BOTS.ALL + `?page=${page}&limit=${limit}`, {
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

export const fetchTelegramBotApi = async (id: number, token: string): Promise<ResponseTelegramBot> => {
    try {
        const response = await fetch(ENDPOINTS.TELEGRAM_BOTS.ALL + `/${id}`, {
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

export const addTelegramBotApi = async (data: AddTelegramBot, token: string): Promise<ResponseTelegramBot> => {
    try {
        const response = await fetch(ENDPOINTS.TELEGRAM_BOTS.ALL, {
            method: "POST",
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

export const editTelegramBotApi = async (data: EditTelegramBot, token: string): Promise<ResponseTelegramBot> => {
    try {
        const response = await fetch(ENDPOINTS.TELEGRAM_BOTS.ALL, {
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

export const deleteTelegramBotApi = async (id: number, token: string): Promise<ResponseDeleteTelegramBot> => {
    try {
        const response = await fetch(ENDPOINTS.TELEGRAM_BOTS.ALL + `/${id}`, {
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

export const webhookStatusTelegramBotApi = async (id: number, token: string): Promise<ResponseWebhookStatus> => {
    try {
        const response = await fetch(ENDPOINTS.TELEGRAM_BOTS.ALL + `/${id}/webhook-status`, {
            method: "GET",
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