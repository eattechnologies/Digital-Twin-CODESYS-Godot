// ---- declaration ----

// ---- implementation ----
//** CRD frame: header + N (1 byte) + seq (UDINT) + timestamp us (UDINT) + N x REAL **//
FOR iIndex := 1 TO Standard.LEN(iq_stConfiguration.sDataHeader) DO
	abSendData[iIndex] := iq_stConfiguration.sDataHeader[iIndex-1];
END_FOR

IF iq_stData.uiNumberOfVariablesToSend > GVL_DigitalTwinConstants.MaxNumberOfVariablesToSend THEN
	iq_stData.uiNumberOfVariablesToSend := GVL_DigitalTwinConstants.MaxNumberOfVariablesToSend;
END_IF

iIndex := Standard.LEN(iq_stConfiguration.sDataHeader);
abSendData[iIndex + 1] := UINT_TO_BYTE(iq_stData.uiNumberOfVariablesToSend);

iq_stData.udiSendSeq := iq_stData.udiSendSeq + 1;
iq_stData.udiSendTimestampUs := udiNowUs;
MEMUtils.MemCpy(ADR(abSendData[iIndex + 2]), ADR(iq_stData.udiSendSeq), 4);
MEMUtils.MemCpy(ADR(abSendData[iIndex + 6]), ADR(iq_stData.udiSendTimestampUs), 4);
MEMUtils.MemCpy(ADR(abSendData[iIndex + 10]), ADR(iq_stData.arDataVariablesToSend[1]), iq_stData.uiNumberOfVariablesToSend * 4);
udiSendDataSize := INT_TO_UDINT(iIndex) + 9 + iq_stData.uiNumberOfVariablesToSend * 4;
