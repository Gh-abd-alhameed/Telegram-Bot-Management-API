import { keepPreviousData, useMutation, useQuery, useQueryClient, type UseQueryResult } from "@tanstack/react-query";
import { useSelector } from "react-redux";
import { access_token } from "@/state/states/authSlice";
import { addAIDatasetApi, assignAIDatasetApi, deleteAIDatasetApi, deleteAssignAIDatasetApi, editAIDatasetApi, fetchAIDatasetApi, fetchAIDatasetsApi } from "@/features/ai_datasets/api/aiDatasetsApi";
import type { AddAIDataset, AssignCategoryAIDataset, EditAIDataset, ResponseAIDataset, ResponsePaginationAIDatasets } from "@/features/ai_datasets";

export const useAiDatasets = (page: number = 1, limit: number = 10): UseQueryResult<ResponsePaginationAIDatasets, Error> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["ai_datasets", "list", page, limit, token],
        queryFn: () => fetchAIDatasetsApi(page, limit, token as string),
        enabled: token ? true : false,
        placeholderData: keepPreviousData
    })
}

export const useAiDataset = (id: number): UseQueryResult<ResponseAIDataset, Error> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["ai_datasets", "detail", id, token],
        queryFn: () => fetchAIDatasetApi(id, token as string),
        enabled: token ? true : false,
    })
}

export const useAddAiDataset = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: AddAIDataset) => addAIDatasetApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["ai_datasets"]
            })
        }
    })
}

export const useEditAiDataset = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: EditAIDataset) => editAIDatasetApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["ai_datasets"]
            })
        }
    })
}

export const useDeleteAiDataset = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (id: number) => deleteAIDatasetApi(id, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["ai_datasets"]
            })
        }
    })
}

export const useAssignCategoryAiDataset = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: ({ dataset_id, category_id }: AssignCategoryAIDataset) => assignAIDatasetApi(dataset_id, category_id, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["ai_datasets"]
            })
        }
    })
}

export const useDeleteAssignCategoryAiDataset = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: ({ dataset_id, category_id }: AssignCategoryAIDataset) => deleteAssignAIDatasetApi(dataset_id, category_id, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["ai_datasets"]
            })
        }
    })
}