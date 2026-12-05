import { Button, Dialog, DialogActions, DialogContent, DialogTitle, FormControl, FormHelperText, Grid, IconButton, Divider, InputLabel, MenuItem, OutlinedInput, Select, Card, Typography, CardHeader, CardContent } from '@mui/material';
import { Fragment } from "react"


import { useForm, Controller, useFieldArray } from "react-hook-form"
import type { AddAIDataset } from "@/features/ai_datasets";
import { useAddAiDataset } from "@/features/ai_datasets/hooks/useAiDatasets";
import { useScopes } from "@/features/scopes";
import { useDepartments } from "@/features/department/hooks/useDepartments";
import DeleteIcon from '@mui/icons-material/Delete';
interface CreateDialogProps {
    open: boolean
    handleClose: any
}

export const CreateDialog = ({ open = false, handleClose = () => { } }: CreateDialogProps) => {
    const { mutate, isPending } = useAddAiDataset()
    const { data: dataScopes, isFetching: isFetchingScopes } = useScopes()
    const { data: dataDepartments, isFetching: isFetchingDepartments } = useDepartments()
    const { register, handleSubmit, control, formState: { errors } } = useForm<AddAIDataset>({
        defaultValues: {
            source: "",
            source_url_or_path: "",
            data_source_type: "",
            doc_type: "",
            scope_id: null,
            department_id: null,
            scope_ids: [],
            department_ids: [],
            is_protected: false,
            year: 0,
            chunks: [
                {
                    title: "",
                    content: "",
                    page: 0,
                    chunk_index: 0,
                    parent_document_id: null,
                    quality_score: null,
                    is_verified_for_training: false,
                }
            ]
        },
    })
    const { fields, append, remove } = useFieldArray({
        name: "chunks",
        control
    })

    const onSubmit = (data: AddAIDataset) => {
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
            component="form" onSubmit={handleSubmit(onSubmit)}
        >
            <DialogTitle>Create</DialogTitle>
            <DialogContent>
                <Grid container size={12} sx={{
                    pt: 1
                }}>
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
                        <Divider
                            variant="middle" >
                            chunks
                        </Divider>
                    </Grid>
                    <Grid container size={12} sx={{ py: 2 }} spacing={2}>
                        {fields.map((_, index) => {
                            return (
                                <Grid key={index} size={12}>
                                    <Card>
                                        <CardHeader
                                            title={
                                                <Typography variant="button">
                                                    #{index}
                                                </Typography>
                                            }
                                            action={
                                                index > 0 && (
                                                    <Grid size={"auto"}>
                                                        <IconButton
                                                            onClick={() => {
                                                                remove(index)
                                                            }}
                                                            aria-label="settings">
                                                            <DeleteIcon color="error" fontSize="small" />
                                                        </IconButton>
                                                    </Grid>
                                                )
                                            }
                                        />
                                        <Divider
                                            variant="fullWidth" />
                                        <CardContent>
                                            <Grid container >
                                                <Grid size={12}>
                                                    <FormControl error={!!errors.chunks?.[index]?.title} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                                                        <InputLabel id="demo-select-small-department_ids">title</InputLabel>
                                                        <OutlinedInput
                                                            {...register(`chunks.${index}.title` as const, {
                                                                required: 'This field is required.',
                                                                minLength: {
                                                                    value: 10,
                                                                    message: "The minimum number of characters is 2.",
                                                                },
                                                                maxLength: {
                                                                    value: 255,
                                                                    message: "The maximum number of characters is 150",
                                                                },
                                                            })}
                                                            autoComplete="off"
                                                            error={!!errors.chunks?.[index]?.title}
                                                            disabled={isPending}
                                                            fullWidth
                                                            inputProps={{ dir: "auto" }}
                                                            size="small"
                                                            label="title"
                                                        />
                                                        {
                                                            !!errors.chunks?.[index]?.title && (
                                                                <FormHelperText>
                                                                    {errors.chunks?.[index]?.title.message}
                                                                </FormHelperText>
                                                            )
                                                        }
                                                    </FormControl>
                                                </Grid>
                                                <Grid size={12}>
                                                    <FormControl error={!!errors.chunks?.[index]?.content} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                                                        <InputLabel >content</InputLabel>
                                                        <OutlinedInput
                                                            {...register(`chunks.${index}.content` as const, {
                                                                required: 'This field is required.',
                                                                minLength: {
                                                                    value: 10,
                                                                    message: "The minimum number of characters is 2.",
                                                                },
                                                                maxLength: {
                                                                    value: 10000,
                                                                    message: "The maximum number of characters is 150",
                                                                },

                                                            })}
                                                            autoComplete="off"
                                                            error={!!errors.chunks?.[index]?.content}
                                                            disabled={isPending}
                                                            fullWidth
                                                            multiline
                                                            // rows={}
                                                            minRows={3}
                                                            inputProps={{ dir: "auto" }}
                                                            size="small"
                                                            label="content"
                                                        />
                                                        {
                                                            !!errors.chunks?.[index]?.content && (
                                                                <FormHelperText>
                                                                    {errors.chunks?.[index]?.content.message}
                                                                </FormHelperText>
                                                            )
                                                        }
                                                    </FormControl>
                                                </Grid>
                                                <Grid size={12}>
                                                    <FormControl error={!!errors.chunks?.[index]?.page} fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                                                        <InputLabel >page</InputLabel>
                                                        <OutlinedInput
                                                            {...register(`chunks.${index}.page` as const, { required: 'This field is required.', pattern: { value: /^[0-9]+$/, message: "The field value is incorrect." } })}
                                                            autoComplete="off"
                                                            error={!!errors.chunks?.[index]?.page}
                                                            disabled={isPending}
                                                            fullWidth
                                                            inputProps={{ dir: "auto" }}
                                                            size="small"
                                                            label="page"
                                                        />
                                                        {
                                                            !!errors.chunks?.[index]?.page && (
                                                                <FormHelperText>
                                                                    {errors.chunks?.[index]?.page.message}
                                                                </FormHelperText>
                                                            )
                                                        }
                                                    </FormControl>
                                                </Grid>
                                                <Grid size={12}>
                                                    <FormControl fullWidth sx={{ minWidth: 120, mb: 2 }} size="small">
                                                        <InputLabel >is verified</InputLabel>
                                                        <Select
                                                            {...register(`chunks.${index}.is_verified_for_training` as const)}
                                                            disabled={isPending}
                                                            label="is verified"
                                                            defaultValue={"false"}
                                                        >
                                                            <MenuItem value={"true"}>
                                                                true
                                                            </MenuItem>
                                                            <MenuItem value={"false"}>
                                                                false
                                                            </MenuItem>
                                                        </Select>
                                                    </FormControl>
                                                </Grid>
                                            </Grid>
                                        </CardContent>
                                    </Card>
                                </Grid>
                            )
                        })}
                    </Grid>
                </Grid>
            </DialogContent>

            <Grid container size={12} sx={{
                px: 3,
                py: 1
            }}>
                <Grid size={12}>
                    <Button fullWidth variant="outlined"
                        onClick={() => {
                            append({
                                title: "",
                                content: "",
                                page: 0,
                                chunk_index: fields.length,
                                parent_document_id: null,
                                quality_score: null,
                                is_verified_for_training: false,
                            })
                        }}>
                        add chunk
                    </Button>
                </Grid>
            </Grid>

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