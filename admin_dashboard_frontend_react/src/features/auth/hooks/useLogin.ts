
import { keepPreviousData, useMutation, useQuery, type UseQueryResult } from "@tanstack/react-query"
import { useNavigate } from "react-router"
import { checkAuthApi, checkPermissionsApi, editAccountPasswordApi, loginApi } from "@/features/auth/api/authApi"
import type { AuthResponse } from "@/features/auth"
import { useDispatch, useSelector } from "react-redux"
import { access_token, login } from "@/state/states/authSlice"
import { ROUTES } from "@/routes/paths"

import type { EditAccountPassword, ResponseAuthME, ResponsePermissions } from "@/features/auth/types/auth.types"



export const useLogin = () => {
    const dispatch = useDispatch()
    const navigate = useNavigate()
    return useMutation({
        mutationFn: loginApi,
        onSuccess: (data: AuthResponse) => {
            dispatch(login({
                access_token: data.data.access_token,
                isAuth: true,
                data: data.data.user
            }))
            navigate(ROUTES.ROOT, {
                replace: true
            })
        },
    })
}

export const useCheckAuth = (): UseQueryResult<ResponseAuthME, Error> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["auth", "currentUser", token],
        queryFn: () => checkAuthApi(token as string),
        enabled: token ? true : false,
        retry: false,
        placeholderData: keepPreviousData,
        refetchInterval: 1000 * 60 * 5,
        staleTime: 1000 * 60 * 5, // 5 دقائق
    })
}
export const useCheckPermissionsAuth = (): UseQueryResult<ResponsePermissions, Error> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["auth", "currentUser", "permissions", token],
        queryFn: () => checkPermissionsApi(token as string),
        enabled: token ? true : false,
        retry: false,
        placeholderData: keepPreviousData,
        refetchInterval: 1000 * 60 * 5,
        staleTime: 1000 * 60 * 5, // 5 دقائق
    })
}

export const useAccountPassword = () => {
    const token = useSelector(access_token)
    return useMutation({
        mutationFn: (data: EditAccountPassword) => editAccountPasswordApi(data, token as string),
    })
}

export const useCheckAccess = () => {
    const { data } = useCheckPermissionsAuth()
    return (permission: string) => {
        return data?.data.includes(permission) ?? false
    }
}