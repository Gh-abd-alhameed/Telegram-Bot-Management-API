
import { ENDPOINTS } from "@/services/endpoints";
import type { AddAIDataset, EditAIDataset, ResponseAIDataset, ResponseCategoryAssignAIDataset, ResponseDeleteAIDataset, ResponsePaginationAIDatasets } from "@/features/ai_datasets";

export const fetchAIDatasetsApi = async (page: number = 1, limit: number = 10, token: string): Promise<ResponsePaginationAIDatasets> => {
    try {
        const response = await fetch(ENDPOINTS.AI_DATASETS.ALL + `?page=${page}&limit=${limit}`, {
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

export const fetchAIDatasetApi = async (id: number, token: string): Promise<ResponseAIDataset> => {
    try {
        const response = await fetch(ENDPOINTS.AI_DATASETS.ALL + `/${id}`, {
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

export const addAIDatasetApi = async (data: AddAIDataset, token: string): Promise<ResponseAIDataset> => {
    try {
        const response = await fetch(ENDPOINTS.AI_DATASETS.ALL, {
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

export const editAIDatasetApi = async (data: EditAIDataset, token: string): Promise<ResponseAIDataset> => {
    try {
        const response = await fetch(ENDPOINTS.AI_DATASETS.ALL, {
            method: "PUT",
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

export const deleteAIDatasetApi = async (id: number, token: string): Promise<ResponseDeleteAIDataset> => {
    try {
        const response = await fetch(ENDPOINTS.AI_DATASETS.ALL + `/${id}`, {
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

export const assignAIDatasetApi = async (dataset_id: number, category_id: number, token: string): Promise<ResponseCategoryAssignAIDataset> => {
    try {
        const response = await fetch(ENDPOINTS.AI_DATASETS.ALL + `/${dataset_id}/category/${category_id}`, {
            method: "POST",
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

export const deleteAssignAIDatasetApi = async (dataset_id: number, category_id: number, token: string): Promise<ResponseCategoryAssignAIDataset> => {
    try {
        const response = await fetch(ENDPOINTS.AI_DATASETS.ALL + `/${dataset_id}/category/${category_id}`, {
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