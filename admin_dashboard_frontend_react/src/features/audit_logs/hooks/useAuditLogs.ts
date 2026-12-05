import { access_token } from "@/state/states/authSlice"
import { useQuery, type UseQueryResult } from "@tanstack/react-query"
import { useSelector } from "react-redux"
import type { ResponsePaginationAuditLogs } from "@/features/audit_logs"
import { fetchAuditLogsApi } from "@/features/audit_logs/api/auditLogsApi"

export const useAuditLogs = (page: number, limit: number): UseQueryResult<ResponsePaginationAuditLogs> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["auditLogs", "list", page, limit, token],
        queryFn: () => fetchAuditLogsApi(page, limit, token as string),
        enabled: token ? true : false,
    })
}