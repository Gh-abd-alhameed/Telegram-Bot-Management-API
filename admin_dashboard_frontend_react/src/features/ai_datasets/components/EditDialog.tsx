import { Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid, InputLabel, MenuItem, OutlinedInput, Select } from "@mui/material"
import { Fragment, useEffect } from "react"
import { useDispatch } from "react-redux"
import { setSnackbar } from "@/state/states/appSlice"

import { Controller, useForm } from "react-hook-form"
import { useScopes } from "@/features/scopes";
import { useDepartments } from "@/features/department/hooks/useDepartments";
import type { EditAIDataset } from "@/features/ai_datasets"
import { useAiDataset, useEditAiDataset } from "@/features/ai_datasets/hooks/useAiDatasets"



interface EditDialogProps {
    open: boolean
    handleClose: any
    rowId: number
}

export const EditDialog = ({ open = false, handleClose = () => { }, rowId }: EditDialogProps) => {
    const dispatch = useDispatch()
    const { data, isError } = useAiDataset(rowId)
    const { mutate, isPending } = useEditAiDataset()
    const { data: dataScopes, isFetching: isFetchingScopes } = useScopes()
    const { data: dataDepartments, isFetching: isFetchingDepartments } = useDepartments()
    const { reset, control, handleSubmit, formState: { errors } } = useForm<EditAIDataset>({
        defaultValues: {
            id: null,
            data_source_type: "",
            source: "",
            source_url_or_path: "",
            title: "",
            content: "",
            doc_type: "",
            scope_id: null,
            department_id: null,
            department_ids: [],
            scope_ids: [],
            year: null,
            page: 0,
            chunk_index: 0,
            is_verified_for_training: false,
            quality_score: 0,
            is_protected: false
        },
    })

    useEffect(() => {
        // تفقد بنية الرد لديك (سواء كانت dataApi.data أو dataApi مباشرة)
        const dataset = data?.data;
        if (dataset) {
            reset({
                id: dataset.id,
                data_source_type: dataset.data_source_type,
                source: dataset.source,
                source_url_or_path: dataset.source_url_or_path,
                title: dataset.title,
                content: dataset.content,
                doc_type: dataset.doc_type,
                scope_id: dataset.scope_id,
                department_id: dataset.department_id,
                department_ids: dataset.department_ids,
                scope_ids: dataset.scope_ids,
                year: dataset.year,
                page: dataset.page,
                chunk_index: dataset.chunk_index,
                is_verified_for_training: dataset.is_verified_for_training,
                quality_score: dataset.quality_score,
                is_protected: dataset.is_protected,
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
    const onSubmit = (data: EditAIDataset) => {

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
                        <FormControl error={!!errors.title} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >title</InputLabel>
                            <Controller
                                name="title"
                                control={control}
                                rules={{
                                    required: 'This field is required.',
                                    minLength: {
                                        value: 10,
                                        message: "The minimum number of characters is 2.",
                                    },
                                    maxLength: {
                                        value: 255,
                                        message: "The maximum number of characters is 150",
                                    },
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            error={!!errors.title}
                                            disabled={isPending}
                                            fullWidth
                                            inputProps={{ dir: "auto" }}
                                            size="small"
                                            label="title"
                                        />
                                        {
                                            !!errors.title && (
                                                <FormHelperText>
                                                    {errors.title.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.content} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >content</InputLabel>
                            <Controller
                                name="content"
                                control={control}
                                rules={{
                                    required: 'This field is required.',
                                    minLength: {
                                        value: 10,
                                        message: "The minimum number of characters is 2.",
                                    },
                                    maxLength: {
                                        value: 10000,
                                        message: "The maximum number of characters is 150",
                                    },
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            error={!!errors.content}
                                            disabled={isPending}
                                            fullWidth
                                            multiline
                                            minRows={3}
                                            inputProps={{ dir: "auto" }}
                                            size="small"
                                            label="content"
                                        />
                                        {
                                            !!errors.content && (
                                                <FormHelperText>
                                                    {errors.content.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.page} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel >page</InputLabel>
                            <Controller
                                name="page"
                                control={control}
                                rules={{ required: 'This field is required.', pattern: { value: /^[0-9]+$/, message: "The field value is incorrect." } }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            error={!!errors.page}
                                            disabled={isPending}
                                            fullWidth
                                            inputProps={{ dir: "auto" }}
                                            size="small"
                                            label="page"
                                        />
                                        {
                                            !!errors.page && (
                                                <FormHelperText>
                                                    {errors.page.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.source} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-source">source</InputLabel>
                            <Controller
                                name="source"
                                control={control}

                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            error={!!errors.source}

                                            disabled={isPending}
                                            fullWidth
                                            inputProps={{ dir: "auto" }}
                                            size="small"
                                            label="source"
                                        />
                                        {
                                            !!errors.source && (
                                                <FormHelperText>
                                                    {errors.source.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.source_url_or_path} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-source_url_or_path">source url or path</InputLabel>
                            <Controller
                                name="source_url_or_path"
                                control={control}

                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            error={!!errors.source_url_or_path}

                                            disabled={isPending}
                                            fullWidth
                                            inputProps={{ dir: "auto" }}
                                            size="small"
                                            label="source url or path"
                                        />
                                        {
                                            !!errors.source_url_or_path && (
                                                <FormHelperText>
                                                    {errors.source_url_or_path.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.data_source_type} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-data_source_type">data source type</InputLabel>
                            <Controller
                                name="data_source_type"
                                control={control}

                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            error={!!errors.data_source_type}

                                            disabled={isPending}
                                            fullWidth
                                            inputProps={{ dir: "auto" }}
                                            size="small"
                                            label="data source type"
                                        />
                                        {
                                            !!errors.data_source_type && (
                                                <FormHelperText>
                                                    {errors.data_source_type.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.doc_type} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-doc_type">doc type</InputLabel>
                            <Controller
                                name="doc_type"
                                control={control}

                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            error={!!errors.doc_type}

                                            disabled={isPending}
                                            fullWidth
                                            inputProps={{ dir: "auto" }}
                                            size="small"
                                            label="doc type"
                                        />
                                        {
                                            !!errors.doc_type && (
                                                <FormHelperText>
                                                    {errors.doc_type.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.year} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-year">year</InputLabel>
                            <Controller
                                name="year"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                    pattern: {
                                        value: /^[0-9]{4}$/,
                                        message: "The field value is incorrect.\n(ex:2026)"
                                    }
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <OutlinedInput
                                            {...field}
                                            autoComplete="off"
                                            error={!!errors.year}

                                            disabled={isPending}
                                            fullWidth
                                            inputProps={{ dir: "auto" }}
                                            size="small"
                                            label="year"
                                        />
                                        {
                                            !!errors.year && (
                                                <FormHelperText>
                                                    {errors.year.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.scope_id} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-scope_id">scope</InputLabel>
                            <Controller
                                name="scope_id"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            error={!!errors.scope_id}
                                            label="scope"
                                            value={field.value || ""}
                                        >
                                            {
                                                isFetchingScopes && (
                                                    <MenuItem>
                                                        Loading......
                                                    </MenuItem>
                                                )
                                            }
                                            {
                                                dataScopes?.data && dataScopes.data.map(el => {
                                                    return (
                                                        <MenuItem key={el.id} value={el.id}>
                                                            {el.name}
                                                        </MenuItem>
                                                    )
                                                })
                                            }
                                        </Select>
                                        {
                                            !!errors.scope_id && (
                                                <FormHelperText >
                                                    {errors.scope_id.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.department_id} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-department_id">department</InputLabel>
                            <Controller
                                name="department_id"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            error={!!errors.department_id}
                                            label="department"
                                            value={field.value || ""}
                                        >
                                            {
                                                isFetchingDepartments && (
                                                    <MenuItem >
                                                        Loading......
                                                    </MenuItem>
                                                )
                                            }
                                            {
                                                dataDepartments?.data && dataDepartments.data.map(el => {
                                                    return (
                                                        <MenuItem key={el.id} value={el.id}>
                                                            {el.name}
                                                        </MenuItem>
                                                    )
                                                })
                                            }
                                        </Select>
                                        {
                                            !!errors.department_id && (
                                                <FormHelperText >
                                                    {errors.department_id.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />
                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.scope_ids} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-scope_ids">scopes</InputLabel>
                            <Controller
                                name="scope_ids"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                    minLength: {
                                        value: 1,
                                        message: "The minimum number of 1"
                                    }
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            multiple
                                            {...field}
                                            disabled={isPending}
                                            error={!!errors.scope_ids}
                                            label="scopes"
                                        >
                                            {
                                                isFetchingScopes && (
                                                    <MenuItem>
                                                        Loading......
                                                    </MenuItem>
                                                )
                                            }
                                            {
                                                dataScopes?.data && dataScopes.data.map(el => {
                                                    return (
                                                        <MenuItem key={el.id} value={el.id}>
                                                            {el.name}
                                                        </MenuItem>
                                                    )
                                                })
                                            }
                                        </Select>
                                        {
                                            !!errors.scope_ids && (
                                                <FormHelperText >
                                                    {errors.scope_ids.message}
                                                </FormHelperText>
                                            )
                                        }
                                    </Fragment>
                                )}
                            />

                        </FormControl>
                    </Grid>
                    <Grid size={12}>
                        <FormControl error={!!errors.department_ids} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                            <InputLabel id="demo-select-small-department_ids">departments</InputLabel>
                            <Controller
                                name="department_ids"
                                control={control}
                                rules={{
                                    required: "This field is required.",
                                    minLength: {
                                        value: 1,
                                        message: "The minimum number of 1"
                                    }
                                }}
                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            multiple
                                            {...field}
                                            disabled={isPending}
                                            error={!!errors.department_ids}
                                            label="departments"
                                        >
                                            {
                                                isFetchingDepartments && (
                                                    <MenuItem >
                                                        Loading......
                                                    </MenuItem>
                                                )
                                            }
                                            {
                                                dataDepartments?.data && dataDepartments.data.map(el => {
                                                    return (
                                                        <MenuItem key={el.id} value={el.id}>
                                                            {el.name}
                                                        </MenuItem>
                                                    )
                                                })
                                            }
                                        </Select>
                                        {
                                            !!errors.department_ids && (
                                                <FormHelperText >
                                                    {errors.department_ids.message}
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
                            <InputLabel >is verified</InputLabel>
                            <Controller
                                name="is_verified_for_training"
                                control={control}
                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            label="is verified"
                                            value={field.value || "false"}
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
                            <InputLabel id="demo-select-small-protected">protected</InputLabel>
                            <Controller
                                name="is_protected"
                                control={control}
                                render={({ field }) => (
                                    <Fragment>
                                        <Select
                                            {...field}
                                            disabled={isPending}
                                            label="protected"
                                            value={field.value || "false"}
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