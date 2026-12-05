import { keepPreviousData, useMutation, useQuery, useQueryClient, type UseQueryResult } from "@tanstack/react-query";
import type { AddAiModel, EditAiModel, ResponseAiModel, ResponsePaginationAiModels } from "@/features/AiModels";
import { useSelector } from "react-redux";
import { access_token } from "@/state/states/authSlice";
import { addAiModelApi, deleteAiModelApi, editAiModelApi, fetchAiModelApi, fetchAiModelsApi } from "@/features/AiModels/api/aiModelsApi";



export const useAiModels = (page: number = 1, limit: number = 10): UseQueryResult<ResponsePaginationAiModels, Error> => {
    const token = useSelector(access_token)
    // page = (page == 0) ? 1 : page
    return useQuery({
        queryKey: ["models", "list", page, limit, token],
        queryFn: () => fetchAiModelsApi(page, limit, token as string),
        enabled: token ? true : false,
        placeholderData: keepPreviousData
    })
}
export const useAiModel = (id: number): UseQueryResult<ResponseAiModel, Error> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["models", "detail", id, token],
        queryFn: () => fetchAiModelApi(id, token as string),
        enabled: token ? true : false,
    })
}


export const useAddAiModel = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: AddAiModel) => addAiModelApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["models"]
            })
            queryClient.invalidateQueries({
                queryKey: ["aiServers"]
            })
        }
    })
}


export const useEditAiModel = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: EditAiModel) => editAiModelApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["models"]
            })
            queryClient.invalidateQueries({
                queryKey: ["aiServers"]
            })
        }
    })
}


export const useDeleteAiModel = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (id: number) => deleteAiModelApi(id, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["models"]
            })
            queryClient.invalidateQueries({
                queryKey: ["aiServers"]
            })
        }
    })
}
