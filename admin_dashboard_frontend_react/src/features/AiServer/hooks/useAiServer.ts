import { keepPreviousData, useMutation, useQuery, useQueryClient,  type UseQueryResult } from "@tanstack/react-query";
import type { AddAiServer, EditAiServer, EditAiServerApiKey, ResponseAiServer, ResponsePaginationAiServers } from "@/features/AiServer";
import { useSelector } from "react-redux";
import { access_token } from "@/state/states/authSlice";
import { addAiServerApi, deleteAiServerApi, editAiServerApi, editAiServerApiKeyApi, fetchAiServerApi, fetchAiServersApi } from "@/features/AiServer/api/aiServersApi";


export const useAiServers = (page: number = 1, limit: number = 10): UseQueryResult<ResponsePaginationAiServers, Error> => {
    const token = useSelector(access_token)
    // page = (page == 0) ? 1 : page
    return useQuery({
        queryKey: ["aiServers", "list", page, limit, token],
        queryFn: () => fetchAiServersApi(page, limit, token as string),
        enabled: token ? true : false,
        placeholderData: keepPreviousData
    })
}
export const useAiServer = (id: number): UseQueryResult<ResponseAiServer, Error> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["aiServers", "detail", id, token],
        queryFn: () => fetchAiServerApi(id, token as string),
        enabled: token ? true : false,
        
    })
}


export const useAddAiServer = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: AddAiServer) => addAiServerApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["aiServers"]
            })
        }
    })
}


export const useEditAiServer = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: EditAiServer) => editAiServerApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["aiServers"]
            })
        }
    })
}

export const useEditAiServerApiKey = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: EditAiServerApiKey) => editAiServerApiKeyApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["aiServers"]
            })
        }
    })
}

export const useDeleteAiServer = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (id: number) => deleteAiServerApi(id, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["aiServers"]
            })
        }
    })
}
