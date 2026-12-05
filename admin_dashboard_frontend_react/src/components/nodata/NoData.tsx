import { Box } from '@mui/material'
import noData from "@/assets/anim/nodata.json"
import { Lottie } from 'lottie-react'

interface NoDataProps {
    width: string
    height: string
}

const NoData = ({ width, height }: NoDataProps) => {
    return (
        <Box sx={{ width: width, height: height }}>
            <Lottie src={noData} loop={true} autoplay={true} />
        </Box>
    )
}

export default NoData