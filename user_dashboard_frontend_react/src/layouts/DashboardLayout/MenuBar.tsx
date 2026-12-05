import PasswordIcon from '@mui/icons-material/Password';
import {
  Menubar,
  MenuRoot,
  MenuTrigger,
  MenuPortal,
  MenuPositioner,
  MenuPopup,
  MenuItem,
  MenuGroup,
  MenuGroupLabel,
} from '@/components/Menubar';
import { useDispatch, useSelector } from 'react-redux';
import { logout, userData } from '@/state/states/authSlice';
import LogoutIcon from '@mui/icons-material/Logout';
import { useState } from 'react';
import { EditPasswordAdmin } from '@/features/auth/components/EditPasswordAdminDialog';
const MenuBar = () => {
  const account = useSelector(userData)
  const dispatch = useDispatch()
  const [openChangePassword, setOpenChangePassword] = useState(false);
  return (
    <Menubar>
      <MenuRoot>
        <MenuTrigger>{account?.username}</MenuTrigger>
        <MenuPortal>
          <MenuPositioner sideOffset={4} alignOffset={-2}>
            <MenuPopup>
              <MenuGroup>
                <MenuGroupLabel>account</MenuGroupLabel>
                <MenuItem onClick={() => {
                  setOpenChangePassword(true)
                }} icon={<PasswordIcon fontSize="small" />}>
                  change password
                </MenuItem>
                <MenuItem onClick={() => {
                  dispatch(logout())
                }} icon={<LogoutIcon fontSize="small" />}>
                  LOGOUT
                </MenuItem>
              </MenuGroup>
            </MenuPopup>
          </MenuPositioner>
        </MenuPortal>
      </MenuRoot>
      {
        openChangePassword && (
          <EditPasswordAdmin open={openChangePassword} handleClose={setOpenChangePassword} />
        )
      }
    </Menubar>
  )
}

export default MenuBar