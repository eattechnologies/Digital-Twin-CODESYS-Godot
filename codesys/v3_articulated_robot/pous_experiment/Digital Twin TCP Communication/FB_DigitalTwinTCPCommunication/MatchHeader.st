// ---- declaration ----
METHOD MatchHeader : INT
// 0 = no match, 1 = header found at i_udiPos, 2 = the stream ends inside a possible header (wait for more bytes)
VAR_INPUT
	i_sHeader	:	STRING;
	i_udiPos	:	UDINT;	// 0-based offset in abStream
END_VAR
VAR
	diLen		:	DINT;
	diI			:	DINT;
	diAvailable	:	DINT;
END_VAR

// ---- implementation ----
diLen := INT_TO_DINT(Standard.LEN(i_sHeader));
diAvailable := UDINT_TO_DINT(udiStreamCount - i_udiPos);
FOR diI := 0 TO diLen - 1 DO
	IF diI >= diAvailable THEN
		MatchHeader := 2;
		RETURN;
	END_IF
	IF abStream[i_udiPos + DINT_TO_UDINT(diI) + 1] <> i_sHeader[diI] THEN
		MatchHeader := 0;
		RETURN;
	END_IF
END_FOR
MatchHeader := 1;
