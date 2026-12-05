import {  Card, CardContent, CardHeader, Chip, Grid, LinearProgress,  Typography } from "@mui/material";

export interface KpiCardProps {
    title: string
    active: number
    inActive: number
    total: number
}

export const KpiCard = ({ title = "card", active = 0, inActive = 0, total = 0 }: KpiCardProps) => {
    return (
        <Grid size={{
            lg: 4,
            xs: 12,
            md: 3,
        }}>
            <Card>
                <CardHeader
                    title={
                        <Typography variant='body1'>
                            {title}
                        </Typography>
                    }
                />
                <CardContent>
                    <Grid container spacing={2}>
                        <Grid container size={"grow"} spacing={2}>
                            <Grid size={"auto"}>
                                <Chip
                                    size="small"
                                    color="success"
                                    variant="outlined"
                                    label={`active: ${active}`}
                                />
                            </Grid>
                            <Grid size={"auto"}>
                                <Chip
                                    size="small"
                                    color="default"
                                    variant="outlined"
                                    label={`inactive: ${inActive}`}
                                />
                            </Grid>
                            <Grid size={"auto"}>
                                <Chip
                                    size="small"
                                    color="default"
                                    variant="outlined"
                                    label={`total: ${total}`}
                                />
                            </Grid>
                        </Grid>
                        <Grid container size={12} spacing={0}>
                            <Grid container size={12} >
                                <Grid size={"grow"}>
                                    <Typography variant="caption" >
                                        Active Rate
                                    </Typography>
                                </Grid>
                                <Grid size={"auto"}>
                                    <Typography variant="caption" >
                                        {`${active > 0 ? Math.round((active / total) * 100) : 0}%`}
                                    </Typography>
                                </Grid>
                            </Grid>
                            <LinearProgress
                                sx={{
                                    width: "100%"
                                }}
                                variant="determinate"
                                value={active > 0 ? Math.round((active / total) * 100) : 0}
                            />
                        </Grid>
                    </Grid>
                </CardContent>
            </Card>
        </Grid>
    );
};