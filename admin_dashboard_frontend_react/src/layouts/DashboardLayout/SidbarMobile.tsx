import { Drawer } from "@mui/material"
import ListMenuSideBar from "@/layouts/DashboardLayout/ListMenuSideBar";
import { selectOpenMenu, toggleSideMenu } from "@/state/states/appSlice";
import { useDispatch, useSelector } from "react-redux";

const SidbarMobile = () => {
    const openMenu = useSelector(selectOpenMenu);
    const dispatch = useDispatch()
    return (
        <Drawer open={openMenu} onClose={() => dispatch(toggleSideMenu())}>
            <ListMenuSideBar />
        </Drawer>
    )
}
export default SidbarMobile