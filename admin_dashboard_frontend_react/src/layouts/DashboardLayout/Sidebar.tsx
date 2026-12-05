import { Box, List, ListItemButton, ListItemIcon } from "@mui/material"

import MultipleStopIcon from '@mui/icons-material/MultipleStop';
import { useDispatch } from "react-redux";
import { toggleSideMenu } from "@/state/states/appSlice";
import ListMenuSideBar from "@/layouts/DashboardLayout/ListMenuSideBar";


const Sidebar = () => {
    const dispatch = useDispatch()
    
    return (
        <Box
            sx={{
                height: "100%",
                maxHeight: "100vh",
                display: "grid",
                gridTemplateRows: "1fr auto",
                transition: 'width 1s cubic-bezier(0.4, 0, 0.2, 1)',
            }}
            // onMouseEnter={() => {
            //     setHover(true)
            // }}
            // onMouseLeave={() => {
            //     setHover(false)
            // }}
        >
            <List component="nav"
                sx={{
                    overflowY: "auto", // إظهار السكرول فقط عند زيادة العناصر
                    minHeight: 0,      // ضروري جداً مع 1fr ليقبل الانكماش داخل الـ Grid
                    // اختياري: تخصيص سكرول نحيف وغير مشوه للشكل
                    scrollBehavior: "smooth",
                    WebkitOverflowScrolling: "touch",
                    scrollbarWidth: "none",
                    scrollbarColor: "#af6f2054 transparent",
                    "&::-webkit-scrollbar": {
                        width: "4px", // عرض نحيف وأنيق
                        display: "none",
                    },
                    "&:hover": {
                        scrollbarWidth: "thin",
                        "&::-webkit-scrollbar": {
                            display: "block",
                        },
                        "&::-webkit-scrollbar-thumb": {
                            backgroundColor: "#AF6E20",
                            borderRadius: "10px",
                        },
                    },
                    "&::-webkit-scrollbar-button": {
                        display: "none",
                        width: 0,
                        height: 0,
                    },
                    "&::-webkit-scrollbar-track": {
                        background: "transparent",
                    },

                    // مقبض السكرول الناعم
                    "&::-webkit-scrollbar-thumb": {
                        backgroundColor: "rgba(175, 111, 32, 0.25)", // لون الشعار بشفافية هادئة
                        borderRadius: "10px",
                        transition: "background-color 0.3s ease, width 0.3s ease",
                    },
                    // تأثير ناعم عند وضع الماوس
                    "&::-webkit-scrollbar-thumb:hover": {
                        backgroundColor: "#f3ab5942",
                    },
                }}>
                <ListMenuSideBar />
            </List>
            <Box>
                <ListItemButton
                    selected={true}
                    onClick={() => { dispatch(toggleSideMenu()) }}
                    sx={{
                        display: "flex",
                        justifyContent: 'center',
                    }}
                >
                    <ListItemIcon
                        sx={{ minWidth: 0 }}

                    >
                        <MultipleStopIcon />
                    </ListItemIcon>
                </ListItemButton>
            </Box>

        </Box>
    )
}

export default Sidebar