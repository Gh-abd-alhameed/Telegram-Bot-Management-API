
import { Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid,  InputLabel, MenuItem, OutlinedInput, Select } from "@mui/material"
import { Fragment, useEffect } from "react"
import { useForm, Controller } from "react-hook-form"
import type { AddAiModel } from "@/features/AiModels";
import { useAddAiModel } from "@/features/AiModels/hooks/useAiModels";
import { useAiServers } from "@/features/AiServer/hooks/useAiServer";
interface CreateDialogProps {
    open: boolean
    handleClose: any
    rowId: number
}
export const AddModelDialog = ({ open = false, handleClose = () => { }, rowId }: CreateDialogProps) => {
    const { mutate, isPending } = useAddAiModel()
    const { data: dataAiServer, isFetching: isFetchingAiServer } = useAiServers(1, 1000)
    const { reset, handleSubmit, control, formState: { errors } } = useForm<AddAiModel>({
        defaultValues: {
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
        if (!rowId) {
            handleClose(false)
        }
        reset({
            server_id: rowId,
            model_identifier: "",
            backend_model_name: "",
            model_capability: "chat",
            max_context_tokens: 0,
            owned_by: "",
            is_enabled: true,
            is_protected: false,
        })
    }, [rowId, reset])


    const onSubmit = (data: AddAiModel) => {
        mutate({
            model_identifier: data.model_identifier,
            backend_model_name: data.backend_model_name,
            server_id: data.server_id,
            model_capability: data.model_capability,
            max_context_tokens: data.max_context_tokens,
            owned_by: data.owned_by,
            is_enabled: Boolean(data.is_enabled),
            is_protected: Boolean(data.is_protected),
        }, {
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
            component="form" onSubmit={handleSubmit(onSubmit)}
        >
            <DialogTitle>Create</DialogTitle>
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
                                            disabled={true}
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
                >create</Button>
            </DialogActions>
        </Dialog >
    )
}