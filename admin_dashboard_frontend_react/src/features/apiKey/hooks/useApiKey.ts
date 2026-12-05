import { keepPreviousData, useMutation, useQuery, useQueryClient, type UseQueryResult } from "@tanstack/react-query";
import type { AddApiKey, AssignRoleKey, ResponseApiKey, ResponsePaginationApiKeys } from "@/features/apiKey";
import { useSelector } from "react-redux";
import { access_token } from "@/state/states/authSlice";
import { addApiKeyApi, assignApiKeyRoleApi, deleteApiKeyApi, deleteAssignApiKeyRoleApi, fetchApiKeyApi, fetchApiKeysApi } from "@/features/apiKey/api/apikeyApi";

export const useApiKeys = (page: number = 1, limit: number = 10): UseQueryResult<ResponsePaginationApiKeys, Error> => {
    const token = useSelector(access_token)
    // page = (page == 0) ? 1 : page
    return useQuery({
        queryKey: ["apikeys", "list", page, limit, token],
        queryFn: () => fetchApiKeysApi(page, limit, token as string),
        enabled: token ? true : false,
        placeholderData: keepPreviousData
    })
}

export const useApiKey = (id: number): UseQueryResult<ResponseApiKey, Error> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["apikeys", "detail", id, token],
        queryFn: () => fetchApiKeyApi(id, token as string),
        enabled: token ? true : false,
        
    })
}

export const useAddApiKey = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: AddApiKey) => addApiKeyApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["apikeys"]
            })
        }
    })
}

export const useDeleteApiKey = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (id: number) => deleteApiKeyApi(id, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["apikeys"]
            })
        }
    })
}

export const useAssignApiKeyRole = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: AssignRoleKey) => assignApiKeyRoleApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["apikeys"]
            })
        }
    })
}

export const useDeleteAssignApiKeyRole = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: ({ api_key_id, role_id }: { api_key_id: number, role_id: number }) => deleteAssignApiKeyRoleApi(api_key_id, role_id, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["apikeys"]
            })
        }
    })
}