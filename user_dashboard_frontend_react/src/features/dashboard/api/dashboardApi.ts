
import { ENDPOINTS } from "@/services/endpoints"
import type { DashboardResponse } from "@/features/dashboard"



export const fetchDashboardApi = async (days: number = 7, top: number = 5, token: string): Promise<DashboardResponse> => {
    try {
        const responce = await fetch(ENDPOINTS.DASHBOARD.ALL + `/summary?days=${days}&top=${top}`, {
            method: "GET",
            headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${token}`,
            }
        })
        if (!responce.ok) {
            const errorData = await responce.json().catch(() => ({}))
            const error = new Error() as any
            error.status = errorData.status || 500
            error.msg = (Array.isArray(errorData.detail) ? `inputs:[${errorData.detail[0].loc.join(",")}] message: ${errorData.detail[0].msg}` : errorData.detail) || errorData.message || ""
            throw error
        }
        return responce.json()
    } catch (error: any) {
        if (error.status) {
            throw error;
        }
        const newError = new Error() as any
        newError.msg = "No internet connection"
        throw newError
    }
}
