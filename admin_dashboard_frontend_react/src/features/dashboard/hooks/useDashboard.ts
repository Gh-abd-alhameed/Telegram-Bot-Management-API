import {  useQuery,  type UseQueryResult } from "@tanstack/react-query";

import { useSelector } from "react-redux";
import { access_token } from "@/state/states/authSlice";
import type { DashboardResponse } from "@/features/dashboard"
import { fetchDashboardApi } from "@/features/dashboard/api/dashboardApi";

export const useDashboard = (days: number = 7, top: number = 5): UseQueryResult<DashboardResponse> => {
    const token = useSelector(access_token)
    return useQuery({
        queryKey: ["dashboard", days, top, token],
        queryFn: () => fetchDashboardApi(days, top, token as string),
        enabled: token ? true : false,
        staleTime: 1000 * 60 * 5,
        refetchInterval: 1000 * 60 * 5
    })
}
