import { Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid, InputLabel, MenuItem, OutlinedInput, Select } from "@mui/material"
import { Fragment, useEffect} from "react"
import { useDispatch } from "react-redux"
import { setSnackbar } from "@/state/states/appSlice"
import { Controller, useForm } from "react-hook-form"
import type { EditAiServer } from "@/features/AiServer"
import { useEditAiServer, useAiServer } from "@/features/AiServer/hooks/useAiServer"

interface EditDialogProps {
    open: boolean
    handleClose: any
    rowId: number
}

export const EditDialog = ({ open = false, handleClose = () => { }, rowId }: EditDialogProps) => {
    const dispatch = useDispatch()
    const { data, isError } = useAiServer(rowId)
    const { mutate, isPending } = useEditAiServer()
    const { reset, control, handleSubmit, formState: { errors } } = useForm<EditAiServer>({
        defaultValues: {
            id: 0,
            name: "",
            base_url: "",
            priority: 1,
            provider_type: "",
            timeout_seconds: 60,
            is_active: true,
            is_protected: false,
        },
    })

    useEffect(() => {
        // تفقد بنية الرد لديك (سواء كانت dataApi.data أو dataApi مباشرة)
        const aiserver = data?.data;
        if (aiserver) {
            reset({
                id: aiserver.id,
                name: aiserver.name,
                base_url: aiserver.base_url,
                priority: aiserver.priority,
                provider_type: aiserver.provider_type,
                timeout_seconds: aiserver.timeout_seconds,
                is_active: Boolean(aiserver.is_active),
                is_protected: Boolean(aiserver.is_protected),
            })
        }
    }, [data, reset]);
    useEffect(() => {
        if (isError) {
            dispatch(
                setSnackbar({
                    open: true,
                    msg: "There is an unexpected problem.",
                    status: "error",
                })
            );
            handleClose(false);
        }
    }, [isError, dispatch]);
    const onSubmit = (data: EditAiServer) => {
        // إطلاق الطلب وتمرير المدخلات
        mutate(data, {
            onSuccess: () => {
                handleClose(false)
            }
        })
    };
    return (
        <Dialog
            fullWidth={true}
            open={open}
            onClose={() => {
                handleClose(false)
            }}
            component={"form"} onSubmit={handleSubmit(onSubmit)}
        >
            <DialogTitle>Edit</DialogTitle>
            <DialogContent>
                <Grid container size={12} sx={{
                    pt: 1
                }}>
                    <Grid size={12}>
                        <FormControl error={!!errors.name} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel>name</InputLabel>
                            <Controller
                                name="name"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                    minLength: {
                                        value: 2,
                                        message: "The minimum number of characters is 2.",
                                    },
                                    maxLength: {
                                        value: 150,
                                        message: "The maximum number of characters is 150",
                                    },
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            error={!!errors.name}

                                            disabled={isPending}
                                            fullWidth
                                            inputProps={{ dir: "auto" }}
                                            size="small"
                                            label="name"
                                        />
                                        {
                                            !!errors.name && (
                                                <FormHelperText>
                                                    {errors.name.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.provider_type} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >provider type</InputLabel>
                            <Controller
                                name="provider_type"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            disabled={isPending}
                                            error={!!errors.provider_type}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="provider type"
                                        />
                                        {
                                            !!errors.provider_type && (
                                                <FormHelperText>
                                                    {errors.provider_type.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.base_url} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel>base url</InputLabel>
                            <Controller
                                name="base_url"
                                control={control}
                                rules={{
                                    required: "This field is required.",

                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            error={!!errors.base_url}
                                            disabled={isPending}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="base url"
                                        />
                                        {
                                            !!errors.base_url && (
                                                <FormHelperText>
                                                    {errors.base_url.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.timeout_seconds} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >timeout seconds</InputLabel>
                            <Controller
                                name="timeout_seconds"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                    pattern: {
                                        value: /^[0-9]+$/,
                                        message: "The field value is incorrect."
                                    }
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            error={!!errors.timeout_seconds}
                                            disabled={isPending}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="timeout seconds"
                                            type="number"
                                        />
                                        {
                                            !!errors.timeout_seconds && (
                                                <FormHelperText>
                                                    {errors.timeout_seconds.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.priority} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >priority</InputLabel>
                            <Controller
                                name="priority"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                    pattern: {
                                        value: /^[0-9]+$/,
                                        message: "The field value is incorrect."
                                    }
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            error={!!errors.priority}
                                            disabled={isPending}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="priority"
                                            type="number"
                                        />
                                        {
                                            !!errors.priority && (
                                                <FormHelperText>
                                                    {errors.priority.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>

                    <Grid size={12}>
                        <FormControl fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel>active</InputLabel>
                            <Controller
                                name="is_active"
                                control={control}

                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            label="active"
                                        >
                                            <MenuItem value={"true"}>
                                                true
                                            </MenuItem>
                                            <MenuItem value={"false"}>
                                                false
                                            </MenuItem>
                                        </Select>
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel>protected</InputLabel>
                            <Controller
                                name="is_protected"
                                control={control}

                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            label="protected"
                                        >
                                            <MenuItem value={"true"}>
                                                true
                                            </MenuItem>
                                            <MenuItem value={"false"}>
                                                false
                                            </MenuItem>
                                        </Select>
                                    </Fragment>
                                )}
                            />


                        </FormControl>
                    </Grid>
                </Grid>
            </DialogContent>
            <DialogActions>
                <Button onClick={() => handleClose(false)}>Cancel</Button>
                <Button
                    type="submit"
                    disabled={isPending}
                    loading={isPending}
                >Save</Button>
            </DialogActions>
        </Dialog>
    )
}