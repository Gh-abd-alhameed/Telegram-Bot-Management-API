import { Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid, InputLabel, MenuItem, OutlinedInput, Select } from "@mui/material"
import { Fragment, useEffect } from "react"
import { useDispatch } from "react-redux"
import { setSnackbar } from "@/state/states/appSlice"
import { Controller, useForm } from "react-hook-form"
import type { EditAiModel } from "@/features/AiModels"
import { useAiModel, useEditAiModel } from "@/features/AiModels/hooks/useAiModels"
import { useAiServers } from "@/features/AiServer/hooks/useAiServer"


interface EditDialogProps {
    open: boolean
    handleClose: any
    rowId: number
}

export const EditDialog = ({ open = false, handleClose = () => { }, rowId }: EditDialogProps) => {
    const dispatch = useDispatch()
    const { data, isError } = useAiModel(rowId)
    const { mutate, isPending } = useEditAiModel()
    const { data: dataAiServer, isFetching: isFetchingAiServer } = useAiServers(1, 1000)
    const { reset, control, handleSubmit, formState: { errors } } = useForm<EditAiModel>({
        defaultValues: {
            id: 0,
            model_identifier: "",
            backend_model_name: "",
            server_id: 0,
            model_capability: "chat",
            max_context_tokens: 0,
            owned_by: "",
            is_enabled: true,
            is_protected: false,
        },
    })

    useEffect(() => {
        // تفقد بنية الرد لديك (سواء كانت dataApi.data أو dataApi مباشرة)
        const aiModel = data?.data;
        if (aiModel) {
            reset({
                id: aiModel.id,
                model_identifier: aiModel.model_identifier,
                backend_model_name: aiModel.backend_model_name,
                server_id: aiModel.server_id,
                model_capability: aiModel.model_capability,
                max_context_tokens: aiModel.max_context_tokens,
                owned_by: aiModel.owned_by,
                is_enabled: Boolean(aiModel.is_enabled),
                is_protected: Boolean(aiModel.is_protected),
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
    const onSubmit = (data: EditAiModel) => {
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
                        <FormControl error={!!errors.server_id} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >server</InputLabel>
                            <Controller
                                name="server_id"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            error={!!errors.server_id}
                                            label="server"
                                            value={field.value || ""}
                                        >
                                            {
                                                isFetchingAiServer && (
                                                    <MenuItem>
                                                        Loading......
                                                    </MenuItem>
                                                )
                                            }
                                            {
                                                dataAiServer?.data && dataAiServer.data?.items.map(el => {
                                                    return (
                                                        <MenuItem key={el.id} value={el.id}>
                                                            {el.name}
                                                        </MenuItem>
                                                    )
                                                })
                                            }
                                        </Select>
                                        {
                                            !!errors.server_id && (
                                                <FormHelperText >
                                                    {errors.server_id.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.model_identifier} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel>identifier</InputLabel>
                            <Controller
                                name="model_identifier"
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
                                            error={!!errors.model_identifier}

                                            disabled={isPending}
                                            fullWidth
                                            inputProps={{ dir: "auto" }}
                                            size="small"
                                            label="identifier"
                                        />
                                        {
                                            !!errors.model_identifier && (
                                                <FormHelperText>
                                                    {errors.model_identifier.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.backend_model_name} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >backend name</InputLabel>
                            <Controller
                                name="backend_model_name"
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
                                            error={!!errors.backend_model_name}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="backend name"
                                        />
                                        {
                                            !!errors.backend_model_name && (
                                                <FormHelperText>
                                                    {errors.backend_model_name.message}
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
                            <InputLabel>capability</InputLabel>
                            <Controller
                                name="model_capability"
                                control={control}
                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            label="capability"
                                        >
                                            <MenuItem value={"chat"}>
                                                chat
                                            </MenuItem>
                                            <MenuItem value={"embeddings"}>
                                                embeddings
                                            </MenuItem>
                                            <MenuItem value={"both"}>
                                                both
                                            </MenuItem>
                                        </Select>
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.max_context_tokens} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >max context tokens</InputLabel>
                            <Controller
                                name="max_context_tokens"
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
                                            autoComplete="off"
                                            disabled={isPending}
                                            error={!!errors.max_context_tokens}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            type="number"
                                            label="max context tokens"
                                        />
                                        {
                                            !!errors.max_context_tokens && (
                                                <FormHelperText>
                                                    {errors.max_context_tokens.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.owned_by} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >owned by</InputLabel>
                            <Controller
                                name="owned_by"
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
                                            error={!!errors.owned_by}
                                            inputProps={{ dir: "auto" }}
                                            fullWidth
                                            size="small"
                                            label="owned by"
                                        />
                                        {
                                            !!errors.owned_by && (
                                                <FormHelperText>
                                                    {errors.owned_by.message}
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
                            <InputLabel>enabled</InputLabel>
                            <Controller
                                name="is_enabled"
                                control={control}

                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            label="enabled"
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