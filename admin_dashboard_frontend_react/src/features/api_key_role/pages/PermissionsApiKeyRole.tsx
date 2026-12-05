import { Box, Button, Card, CardContent, CardHeader, Grid, LinearProgress, Typography } from '@mui/material';
import Divider from '@mui/material/Divider';
import NoData from '@/components/nodata/NoData';
import { useMemo } from 'react';
import { usePermissions } from '@/hooks/usePermissions';
import { useNavigate, useParams } from 'react-router';
import type { Permissions } from '@/app/types/permissions.type';
import Masonry from '@mui/lab/Masonry';
import { Fragment } from 'react/jsx-runtime';
import { ROUTES } from '@/routes/paths';
import { useApiKeyRole, useAssignApiKeyRole, useDeleteApiKeyRolePermission } from '@/features/api_key_role/hooks/useApiKeyRole';
export const PermissionsApiKeyRole = () => {
    const params = useParams()
    const navigate = useNavigate()
    const { data: dataApiKeyRole,  isError: isErrorApiKeyRole } = useApiKeyRole(Number(params.apikeyRoleId))
    const { data: dataPermissions } = usePermissions()
    const { mutate: mutateAssign, isPending: isPendingAssign } = useAssignApiKeyRole()
    const { mutate: mutateDelete, isPending: isPendingDelete } = useDeleteApiKeyRolePermission()
    // const permissionRole = dataRole?.data.permissions.map(el=> el.backend_code)
    const groupedPermissions = useMemo(() => {
        if (!dataPermissions || !dataPermissions?.data || !Array.isArray(dataPermissions.data.items)) return {};
        return dataPermissions.data.items.reduce((previousValue, currentValue) => {
            const key = currentValue.group_name;
            if (!previousValue[key]) {
                previousValue[key] = []
            }
            previousValue[key].push(currentValue)
            return previousValue
        }, {} as Record<string, Permissions[]>)
    }, [dataPermissions])
    if (isErrorApiKeyRole) return navigate(ROUTES.DASHBOARD.API_KEY_ROLE)
    return (
        <Box>
            {
                (isPendingAssign || isPendingDelete) && (
                    <Box sx={{
                        pb: 1
                    }}>
                        <LinearProgress aria-label="Loading…" variant="indeterminate" />
                    </Box>
                )
            }
            <Grid container size={12}>
                <Box sx={{
                    width: "100%",
                    display: "flex",
                    alignItems: "center"
                }}>
                    <Box sx={{ flexGrow: 1 }}>
                        <Typography variant="h5" component={"div"}>
                            {dataApiKeyRole?.data ? dataApiKeyRole?.data?.role_name : "Roles"}
                        </Typography>
                    </Box>
                </Box>
                <Grid size={12} sx={{
                    py: 1,
                }}>
                    <Divider orientation="horizontal" sx={{ width: "100%" }} variant="fullWidth" />
                </Grid>
                <Masonry columns={{ xs: 1, sm: 2, md: 3, lg: 4, xl: 6 }} spacing={2}>
                    <Fragment>
                        {
                            (dataPermissions?.data || dataPermissions?.data?.items) && Object.keys(groupedPermissions).map((el) => {
                                return (
                                    <Card key={el} >
                                        <CardHeader
                                            title={
                                                <Typography variant="button">
                                                    {el}
                                                </Typography>
                                            }
                                        />
                                        <Divider sx={{
                                        }} variant="fullWidth" />
                                        <CardContent>
                                            <Grid container spacing={1}>
                                                {
                                                    Array.isArray(groupedPermissions[el]) && groupedPermissions[el]?.map(el => {

                                                        return (
                                                            <Grid key={el.backend_code} size={12}>
                                                                <Button
                                                                    fullWidth
                                                                    variant="contained"
                                                                    onClick={() => {
                                                                        if (dataApiKeyRole?.data.permissions.some(item => item.backend_code === el.backend_code)) {
                                                                            mutateDelete({
                                                                                role_id: Number(params?.apikeyRoleId),
                                                                                perm_id: el.id
                                                                            })
                                                                        } else {
                                                                            mutateAssign({
                                                                                api_key_role_id: Number(params?.apikeyRoleId),
                                                                                permission_id: el.id
                                                                            })
                                                                        }
                                                                    }}
                                                                    color={dataApiKeyRole?.data.permissions.some(item => item.backend_code === el.backend_code) ? 'success' : "primary"}
                                                                >
                                                                    <Typography variant="caption">
                                                                        {el.display_name}
                                                                    </Typography>
                                                                </Button>
                                                            </Grid>
                                                        )
                                                    })
                                                }
                                            </Grid>
                                        </CardContent>
                                    </Card>
                                )
                            })
                        }
                    </Fragment>
                </Masonry>
                <Grid size={12}>
                    {
                        (!dataPermissions?.data || !dataPermissions?.data?.items || dataPermissions?.data?.items?.length <= 0) && (
                            <NoData width={"100%"} height='200px' />
                        )
                    }
                </Grid>
            </Grid>
        </Box >
    )
}

