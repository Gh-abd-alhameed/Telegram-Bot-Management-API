import { AppBar, Box,  IconButton,  Toolbar } from "@mui/material"
import LogoSite from "@/assets/images/logo.svg"
import MenuIcon from '@mui/icons-material/Menu';

import LightModeIcon from '@mui/icons-material/LightMode';
import DarkModeIcon from '@mui/icons-material/DarkMode';
import { useDispatch, useSelector } from "react-redux";
import { darkMode, toggleDarkMode, toggleSideMenu } from "@/state/states/appSlice";
import { useNavigate } from "react-router";
import { ROUTES } from "@/routes/paths";

import MenuBar from "@/layouts/DashboardLayout/MenuBar"
import { Fragment } from "react/jsx-runtime";

const Navbar = () => {
    const mode_dark = useSelector(darkMode)
    const dispatch = useDispatch()
    const navigate = useNavigate()


    return (
        <Box sx={{ flexGrow: 1 }}>

            <AppBar position="static">
                <Toolbar>
                    {
                        window.innerWidth < 992 && (
                            <Fragment>
                                <IconButton
                                    size="large"
                                    edge="start"
                                    color="inherit"
                                    aria-label="menu"
                                    onClick={() => {
                                        dispatch(toggleSideMenu())
                                    }}
                                >
                                    <MenuIcon />
                                </IconButton>
                                <Box sx={{ width: 10 }}></Box>
                            </Fragment>
                        )
                    }
                    <Box sx={{ flexGrow: 1, display: "flex", alignItems: 'center' }}>
                        <img src={LogoSite} width={"45px"} alt="" onClick={() => {
                            navigate(ROUTES.ROOT)
                        }} />
                    </Box>
                    <Box sx={{ display: "flex", alignItems: "center" }}>
                        <IconButton
                            onClick={() => {
                                dispatch(toggleDarkMode())
                            }}
                        >
                            {
                                mode_dark ? (<DarkModeIcon fontSize="small" />) : (<LightModeIcon fontSize="small" />)
                            }
                        </IconButton>
                        <Box sx={{ width: "10px" }}></Box>
                        <MenuBar />
                    </Box>

                </Toolbar>
            </AppBar>
        </Box>
    )
}

export default Navbar