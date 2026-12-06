// ---- declaration ----
TYPE ST_DigitalTwinTCPConfiguration :
STRUCT
	sIpAddress			:	NBS.IPADDRESS	:=	'127.0.0.1';
	uiPort				:	UINT			:=	50003;

	sDataHeader			:	STRING			:=	'CRD';
	sEventHeader		:	STRING			:=	'EVT';
	sCommandHeader		:	STRING			:=	'CMD';
	timSendDataTime		:	TIME			:=	T#10MS;
	timReceiveDataTime	:	TIME			:=	T#10MS;	// not used: the socket is read every cycle
END_STRUCT
END_TYPE
