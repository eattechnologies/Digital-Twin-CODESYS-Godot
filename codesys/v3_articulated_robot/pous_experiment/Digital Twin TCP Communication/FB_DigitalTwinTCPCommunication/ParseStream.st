// ---- declaration ----
METHOD ParseStream
// Consumes every whole frame in abStream and keeps an incomplete one for the next call.
VAR_INPUT
	i_udiNowUs		:	UDINT;
END_VAR
VAR
	udiPos			:	UDINT;	// 0-based offset in abStream; byte at offset o is abStream[o + 1]
	udiAvailable	:	UDINT;
	udiDataLen		:	UDINT;
	udiCmdLen		:	UDINT;
	udiN			:	UDINT;
	udiSize			:	UDINT;
	iData			:	INT;
	iCmd			:	INT;
	udiI			:	UDINT;
END_VAR

// ---- implementation ----
udiDataLen := INT_TO_UDINT(Standard.LEN(iq_stConfiguration.sDataHeader));
udiCmdLen := INT_TO_UDINT(Standard.LEN(iq_stConfiguration.sCommandHeader));
udiPos := 0;

WHILE udiPos < udiStreamCount DO
	udiAvailable := udiStreamCount - udiPos;
	iData := THIS^.MatchHeader(i_sHeader := iq_stConfiguration.sDataHeader, i_udiPos := udiPos);
	iCmd := THIS^.MatchHeader(i_sHeader := iq_stConfiguration.sCommandHeader, i_udiPos := udiPos);

	IF iData = 1 THEN
		// header + N + seq + timestamp + N x REAL
		IF udiAvailable < udiDataLen + 9 THEN
			EXIT;
		END_IF
		udiN := BYTE_TO_UDINT(abStream[udiPos + udiDataLen + 1]);
		IF udiN > GVL_DigitalTwinConstants.MaxNumberOfVariablesToReceive THEN
			udiPos := udiPos + 1;
			iq_stData.udiBytesDiscarded := iq_stData.udiBytesDiscarded + 1;
		ELSE
			udiSize := udiDataLen + 9 + udiN * 4;
			IF udiAvailable < udiSize THEN
				EXIT;
			END_IF
			MEMUtils.MemCpy(ADR(iq_stData.udiEchoSeq), ADR(abStream[udiPos + udiDataLen + 2]), 4);
			MEMUtils.MemCpy(ADR(iq_stData.udiEchoTimestampUs), ADR(abStream[udiPos + udiDataLen + 6]), 4);
			IF udiN > 0 THEN
				MEMUtils.MemCpy(ADR(iq_stData.arDataVariablesToReceive[1]), ADR(abStream[udiPos + udiDataLen + 10]), udiN * 4);
			END_IF
			iq_stData.uiNumberOfVariablesToReceive := UDINT_TO_UINT(udiN);
			iq_stData.udiEchoReceiveUs := i_udiNowUs;
			iq_stData.udiRttUs := i_udiNowUs - iq_stData.udiEchoTimestampUs;
			iq_stData.udiEchoCount := iq_stData.udiEchoCount + 1;
			iq_stData.xNewEcho := TRUE;
			udiPos := udiPos + udiSize;
		END_IF

	ELSIF iCmd = 1 THEN
		// header + id (1 byte) + value (REAL)
		udiSize := udiCmdLen + 5;
		IF udiAvailable < udiSize THEN
			EXIT;
		END_IF
		IF iq_stData.uiCommandCount < GVL_DigitalTwinConstants.CommandQueueSize THEN
			iq_stData.uiCommandCount := iq_stData.uiCommandCount + 1;
			iq_stData.ausiCommandId[iq_stData.uiCommandCount] := BYTE_TO_USINT(abStream[udiPos + udiCmdLen + 1]);
			MEMUtils.MemCpy(ADR(iq_stData.arCommandValue[iq_stData.uiCommandCount]), ADR(abStream[udiPos + udiCmdLen + 2]), 4);
		END_IF
		udiPos := udiPos + udiSize;

	ELSIF iData = 2 OR iCmd = 2 THEN
		EXIT;	// partial header at the end of the stream

	ELSE
		udiPos := udiPos + 1;	// garbage: resync one byte at a time
		iq_stData.udiBytesDiscarded := iq_stData.udiBytesDiscarded + 1;
	END_IF
END_WHILE

// Keep the unparsed tail at the start of the buffer
IF udiPos >= udiStreamCount THEN
	udiStreamCount := 0;
ELSIF udiPos > 0 THEN
	udiStreamCount := udiStreamCount - udiPos;
	// forward byte copy: the regions overlap and the destination is before the source
	FOR udiI := 1 TO udiStreamCount DO
		abStream[udiI] := abStream[udiI + udiPos];
	END_FOR
END_IF
