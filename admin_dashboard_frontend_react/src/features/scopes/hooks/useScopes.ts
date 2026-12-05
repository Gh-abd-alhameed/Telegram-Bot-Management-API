import { keepPreviousData, useMutation, useQuery, useQueryClient, type UseQueryResult } from "@tanstack/react-query";
import type { RequestScope, ResponseScopes } from "@/features/scopes";
import { useSelector } from "react-redux";
import { access_token } from "@/state/states/authSlice";
import { addScopesApi, deleteScopesApi, editScopeApi, fetchScopeApi, fetchScopesApi } from "@/features/scopes/api/scpoesApi";
import type { ResponseScope, ScopeType } from "../types/scopes.type";


export const useScopes = (): UseQueryResult<ResponseScopes> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["scopes", "list", token],
        queryFn: () => fetchScopesApi(token as string),
        enabled: token ? true : false,
    })
}

export const useScope = (id: number): UseQueryResult<ResponseScope> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["scopes", "detail", id, token],
        queryFn: () => fetchScopeApi(id, token as string),
        enabled: Boolean(token && id),
        placeholderData: keepPreviousData
    })
}


export const useEditScope = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (data: ScopeType) => editScopeApi(data, token as string),
        onSuccess() {
            queryClient.invalidateQueries({
                queryKey: ["scopes"]
            })
        },
    })
}

export const useAddScope = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (data: RequestScope) => addScopesApi(data, token as string),
        onSuccess() {
            queryClient.invalidateQueries({
                queryKey: ["scopes"]
            })
        },
    })
}

export const useDeleteScope = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient();
    return useMutation({
        mutationFn: (id: number) => deleteScopesApi(id, token as string),
        onSuccess() {
            queryClient.invalidateQueries({
                queryKey: ["scopes"]
            })
        },
    })
}