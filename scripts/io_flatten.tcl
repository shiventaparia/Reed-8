source $::env(SETUP)
foreach c {sg13g2_IOPadIn sg13g2_IOPadOut16mA sg13g2_IOPadIOVdd sg13g2_IOPadVdd sg13g2_IOPadVss sg13g2_IOPadIOVss sg13g2_Clamp_N43N43D4R sg13g2_Clamp_N8N8D sg13g2_Clamp_P8N8D sg13g2_DCNDiode sg13g2_DCPDiode sg13g2_RCClampInverter sg13g2_SecondaryProtection sg13g2_LevelDown sg13g2_GateLevelUpInv sg13g2_LevelUpInv sg13g2_RCClampResistor} {
 foreach i {1 2} {flatten class "-circuit$i $c"}
}
