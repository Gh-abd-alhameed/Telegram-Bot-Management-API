import {  Grid, Typography } from '@mui/material';
import './App.css'
import logo from "@/assets/images/logo.svg"
function App() {

  return (
    <Grid container size={12} sx={{
      width: "100%",
      height: "100%",
      alignItems: "center",
      justifyContent: "center",
      alignContent: "center",
      flexDirection: "column"
    }}>
      <img src={logo} width={"130px"} alt="" />
      <Typography variant='h4'>
        Welcome!
      </Typography>
    </Grid>
  )
}

export default App
