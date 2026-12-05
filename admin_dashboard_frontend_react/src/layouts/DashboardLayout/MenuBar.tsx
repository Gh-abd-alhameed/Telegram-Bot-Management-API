
import InfoIcon from '@mui/icons-material/Info';

import PasswordIcon from '@mui/icons-material/Password';
import AdminPanelSettingsIcon from '@mui/icons-material/AdminPanelSettings';
import {
  Menubar,
  MenuRoot,
  MenuTrigger,
  MenuPortal,
  MenuPositioner,
  MenuPopup,
  MenuItem,
  MenuSeparator,
  MenuGroup,
  MenuGroupLabel,
} from '@/components/Menubar';
import { useNavigate } from 'react-router';
import { useDispatch, useSelector } from 'react-redux';
import { logout, userData } from '@/state/states/authSlice';
import LogoutIcon from '@mui/icons-material/Logout';
import { ROUTES } from '@/routes/paths';
import { Fragment, useState } from 'react';
import { EditPasswordAdmin } from '@/features/auth/components/EditPasswordAdminDialog';
import { useCheckAccess } from '@/features/auth/hooks/useLogin';
const MenuBar = () => {
  const account = useSelector(userData)
  const dispatch = useDispatch()
  const navigate = useNavigate()
  const checkAccess = useCheckAccess()
  const [openChangePassword, setOpenChangePassword] = useState(false);
  return (
    <Menubar>
      <MenuRoot>
        <MenuTrigger>{account?.username}</MenuTrigger>
        <MenuPortal>
          <MenuPositioner sideOffset={4} alignOffset={-2}>
            <MenuPopup>
              {
                checkAccess("audit_log_view") && (
                  <Fragment>
                    <MenuGroup>
                      <MenuGroupLabel>General</MenuGroupLabel>
                      <MenuItem onClick={() => {
                        navigate(ROUTES.DASHBOARD.LOGS)
                      }} icon={<InfoIcon fontSize="small" />}>Logs</MenuItem>
                    </MenuGroup>
                    <MenuSeparator />
                  </Fragment>
                )
              }
              {
                (checkAccess("role_view") || checkAccess("api_key_role_view")) && (
                  <Fragment>
                    <MenuGroup>
                      <MenuGroupLabel>PERMATIONS</MenuGroupLabel>
                      <MenuItem onClick={() => {
                        navigate(ROUTES.DASHBOARD.ROLES)
                      }} icon={<AdminPanelSettingsIcon fontSize="small" />}>
                        Roles
                      </MenuItem>
                      <MenuItem onClick={() => {
                        navigate(ROUTES.DASHBOARD.API_KEY_ROLE)
                      }} icon={<AdminPanelSettingsIcon fontSize="small" />}>
                        Api Key Roles
                      </MenuItem>
                    </MenuGroup>
                    <MenuSeparator />
                  </Fragment>
                )}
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