import { keepPreviousData, useMutation, useQuery, useQueryClient, type UseQueryResult } from "@tanstack/react-query";
import type { AddTelegramBot, EditTelegramBot, ResponsePaginationTelegramBots, ResponseTelegramBot } from "@/features/telegram";
import { useSelector } from "react-redux";
import { access_token } from "@/state/states/authSlice";
import { addTelegramBotApi, deleteTelegramBotApi, editTelegramBotApi, fetchTelegramBotApi, fetchTelegramBotsApi, webhookStatusTelegramBotApi } from "@/features/telegram/api/telegramApi";


export const useTelegramBots = (page: number = 1, limit: number = 10): UseQueryResult<ResponsePaginationTelegramBots, Error> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["telegramBot", "list", page, limit, token],
        queryFn: () => fetchTelegramBotsApi(page, limit, token as string),
        enabled: token ? true : false,
        placeholderData: keepPreviousData
    })
}
export const useTelegramBot = (id: number): UseQueryResult<ResponseTelegramBot, Error> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["telegramBot", "detail", id, token],
        queryFn: () => fetchTelegramBotApi(id, token as string),
        enabled: token ? true : false,
       
    })
}


export const useAddTelegramBot = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: AddTelegramBot) => addTelegramBotApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["telegramBot"]
            })
        }
    })
}


export const useEditTelegramBot = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: EditTelegramBot) => editTelegramBotApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["telegramBot"]
            })
        }
    })
}

export const useDeleteTelegramBot = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (id: number) => deleteTelegramBotApi(id, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["telegramBot"]
            })
        }
    })
}

export const useWebhookStatusTelegramBot = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (id: number) => webhookStatusTelegramBotApi(id, token as string),
        onSuccess: (_data, variables) => {
            queryClient.invalidateQueries({
                queryKey: ["telegramBot", "detail", variables, token]
            })
        }
    })
}
