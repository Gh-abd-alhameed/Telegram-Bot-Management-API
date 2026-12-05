import { createSlice } from '@reduxjs/toolkit'
import type { PayloadAction } from '@reduxjs/toolkit'
import type { RootState } from '@/state/store'



export interface Snackbar {
    open: boolean
    msg: string
    status: "success" | "error" | "info"
}

export interface AppState {
    openMenu: boolean,
    darkMode: boolean,
    snackbar: Snackbar
}

const initialState: AppState = {
    openMenu: false,
    darkMode: true,
    snackbar: {
        open: false,
        msg: "",
        status: "info"
    }
}

export const appSlice = createSlice({
    name: "app",
    initialState,
    reducers: {
        toggleSideMenu: state => {
            state.openMenu = !state.openMenu
        },
        toggleDarkMode: state => {
            state.darkMode = !state.darkMode
        },
        setSnackbar: (state, action: PayloadAction<Snackbar>) => {
            state.snackbar.msg = action.payload.msg
            state.snackbar.open = action.payload.open
            state.snackbar.status = action.payload.status
        }
    }
})


export const { toggleSideMenu, toggleDarkMode, setSnackbar } = appSlice.actions;

export const selectOpenMenu = (state: RootState) => state.app.openMenu
export const darkMode = (state: RootState) => state.app.darkMode
export const selectSnackbar = (state: RootState) => state.app.snackbar

export default appSlice.reducer