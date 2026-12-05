import { QueryClientProvider } from "@tanstack/react-query";

import { queryClient } from '@/app/queryClient'
import { router } from "@/routes";
import { RouterProvider } from "react-router";
import { ReactQueryDevtools } from '@tanstack/react-query-devtools'
import { ThemeProvider, CssBaseline,  Snackbar, Alert } from "@mui/material";
import { lightThemeApp, darkThemeApp } from '@/app/theme/index';


import { store } from "@/state/store"
import { Provider, useDispatch, useSelector } from 'react-redux'
import { darkMode, selectSnackbar, setSnackbar } from "@/state/states/appSlice";



function AppThemed() {
    const mode_dark = useSelector(darkMode);
    const snackbar = useSelector(selectSnackbar)
    const dispatch = useDispatch()
    return (
        <ThemeProvider theme={mode_dark ? darkThemeApp : lightThemeApp}>
            <CssBaseline />
            {
                snackbar.open && (
                    <Snackbar
                        anchorOrigin={{ vertical: "bottom", horizontal: "center" }}
                        open={snackbar.open}

                        onClose={() => {
                            dispatch(setSnackbar({
                                msg: "",
                                open: false,
                                status: "info"
                            }))
                        }}
                        autoHideDuration={10000}
                        key={"bottom" + "center"}
                    >
                        <Alert severity={snackbar.status}>{snackbar.msg}</Alert>
                    </Snackbar>
                )
            }
            <RouterProvider router={router} />
        </ThemeProvider >
    );
}

export default function AppProviders() {


    return (
        <Provider store={store}>
            <QueryClientProvider client={queryClient}>
                <AppThemed />
                <ReactQueryDevtools initialIsOpen={false} />
            </QueryClientProvider>
        </Provider>
    )
}