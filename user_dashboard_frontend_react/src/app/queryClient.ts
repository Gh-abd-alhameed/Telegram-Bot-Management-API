import { setSnackbar } from "@/state/states/appSlice";
import { logout } from "@/state/states/authSlice";
import { store } from "@/state/store";
import { MutationCache, QueryCache, QueryClient } from "@tanstack/react-query";


export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60,
      retry: 2,
      gcTime: 1000 * 60,
    },
  },
  queryCache: new QueryCache({
    onError: (error: any) => {
      store.dispatch(setSnackbar({
        msg: error.msg,
        open: true,
        status: "error"
      }))
      if (error.status == 401) {
        store.dispatch(logout())
      }
    },
  }),
  mutationCache: new MutationCache({
    onSuccess: () => {
      store.dispatch(setSnackbar({
        msg: "success",
        open: true,
        status: "success"
      }))
    },
    onError: (error: any) => {
      store.dispatch(setSnackbar({
        msg: error.msg,
        open: true,
        status: "error"
      }))
    }
  })
})