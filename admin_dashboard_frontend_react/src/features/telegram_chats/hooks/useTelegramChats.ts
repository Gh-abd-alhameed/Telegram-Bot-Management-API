import { keepPreviousData, useMutation, useQuery, useQueryClient, type UseQueryResult } from "@tanstack/react-query";
import type { EditTelegramChat, ResponsePaginationTelegramChats, ResponseTelegramChat } from "@/features/telegram_chats";
import { useSelector } from "react-redux";
import { access_token } from "@/state/states/authSlice";
import { deleteTelegramChatApi, editTelegramChatApi, fetchTelegramChatApi, fetchTelegramChatsApi } from "@/features/telegram_chats/api/telegramChatsApi";


export const useTelegramChats = (page: number = 1, limit: number = 10): UseQueryResult<ResponsePaginationTelegramChats, Error> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["telegramChats", "list", page, limit, token],
        queryFn: () => fetchTelegramChatsApi(page, limit, token as string),
        enabled: token ? true : false,
        placeholderData: keepPreviousData
    })
}
export const useTelegramChat = (id: number): UseQueryResult<ResponseTelegramChat, Error> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["telegramChats", "detail", id, token],
        queryFn: () => fetchTelegramChatApi(id, token as string),
        enabled: token ? true : false,
       
    })
}

export const useEditTelegramChat = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (data: EditTelegramChat) => editTelegramChatApi(data, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["telegramChats"]
            })
        }
    })
}

export const useDeleteTelegramChat = () => {
    const token = useSelector(access_token)
    const queryClient = useQueryClient()
    return useMutation({
        mutationFn: (id: number) => deleteTelegramChatApi(id, token as string),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["telegramChats"]
            })
        }
    })
}