# coding=utf-8
import copy
import gzip
import json
import uuid

import websockets
from config.env import HuoshanConfig
class TTS:

    MESSAGE_TYPES = {11: "audio-only server response", 12: "frontend server response", 15: "error message from server"}
    MESSAGE_TYPE_SPECIFIC_FLAGS = {0: "no sequence number", 1: "sequence number > 0",
                                   2: "last message from server (seq < 0)", 3: "sequence number < 0"}
    MESSAGE_SERIALIZATION_METHODS = {0: "no serialization", 1: "JSON", 15: "custom type"}
    MESSAGE_COMPRESSIONS = {0: "no compression", 1: "gzip", 15: "custom compression method"}


    # version: b0001 (4 bits)
    # header size: b0001 (4 bits)
    # message type: b0001 (Full client request) (4bits)
    # message type specific flags: b0000 (none) (4bits)
    # message serialization method: b0001 (JSON) (4 bits)
    # message compression: b0001 (gzip) (4bits)
    # reserved data: 0x00 (1 byte)
    default_header = bytearray(b'\x11\x10\x11\x00')

    request_json = {
        "app": {
            "appid": HuoshanConfig.HUOSHAN_APP_ID,
            "token": "access_token",
            "cluster": HuoshanConfig.HUOSHAN_CLUSTER
        },
        "user": {
            "uid": HuoshanConfig.HUOSHAN_UID
        },
        "audio": {
            "voice_type": "xxx",
            "encoding": "mp3",
            "speed_ratio": 1.0,
            "volume_ratio": 1.0,
            "pitch_ratio": 1.0,
        },
        "request": {
            "reqid": "xxx",
            "text": "字节跳动语音合成。",
            "text_type": "plain",
            "operation": "xxx"
        }
    }

    @classmethod
    async def submit(cls,voice_type: str, text: str, encoding: str = "mp3"):
        submit_request_json = copy.deepcopy(cls.request_json)
        submit_request_json["audio"]["voice_type"] = voice_type
        submit_request_json["request"]["reqid"] = str(uuid.uuid4())
        submit_request_json["request"]["operation"] = "submit"
        submit_request_json['request']["text"] = text
        submit_request_json["audio"]["encoding"] = encoding
        payload_bytes = str.encode(json.dumps(submit_request_json))
        payload_bytes = gzip.compress(payload_bytes)
        full_client_request = bytearray(cls.default_header)
        full_client_request.extend((len(payload_bytes)).to_bytes(4, 'big'))
        full_client_request.extend(payload_bytes)
        # print("request json: ", submit_request_json)
        # print("\nrequest bytes: ", full_client_request)
        header = {"Authorization": f"Bearer; {HuoshanConfig.HUOSHAN_TOKEN}"}
        async with websockets.connect(HuoshanConfig.HUOSHAN_API_URL, additional_headers=header, ping_interval=None) as ws:
            await ws.send(full_client_request)
            loop=True
            while loop:
                res = await ws.recv()
                async for x in  cls.parse_response_stream(res):
                    if x is True:
                        loop=False
                        break
                    elif x is False:
                        break
                    else:
                        yield x
            # print("\nclosing the connection...")


    # @classmethod
    # async def query(cls,voice_type:str,text:str,encoding:str="mp3"):
    #     query_request_json = copy.deepcopy(cls.request_json)
    #     query_request_json["audio"]["voice_type"] = voice_type
    #     query_request_json["request"]["reqid"] = str(uuid.uuid4())
    #     query_request_json["request"]["operation"] = "query"
    #     query_request_json['request']["text"] = text
    #     query_request_json["audio"]["encoding"] = encoding
    #     payload_bytes = str.encode(json.dumps(query_request_json))
    #     payload_bytes = gzip.compress(payload_bytes)  # if no compression, comment this line
    #     full_client_request = bytearray(cls.default_header)
    #     full_client_request.extend((len(payload_bytes)).to_bytes(4, 'big'))  # payload size(4 bytes)
    #     full_client_request.extend(payload_bytes)  # payload
    #     print("\n------------------------ test 'query' -------------------------")
    #     print("request json: ", query_request_json)
    #     print("\nrequest bytes: ", full_client_request)
    #     file_to_save = open("test_query.mp3", "wb")
    #     header = {"Authorization": f"Bearer; {HuoshanSettings.HUOSHAN_TOKEN}"}
    #     async with websockets.connect(HuoshanSettings.HUOSHAN_API_URL, extra_headers=header, ping_interval=None) as ws:
    #         await ws.send(full_client_request)
    #         res = await ws.recv()
    #         await cls.parse_response(res, file_to_save)
    #         file_to_save.close()
    #         print("\nclosing the connection...")


    @classmethod
    async def parse_response_stream(cls, res):
        protocol_version = res[0] >> 4
        header_size = res[0] & 0x0f
        message_type = res[1] >> 4
        message_type_specific_flags = res[1] & 0x0f
        serialization_method = res[2] >> 4
        message_compression = res[2] & 0x0f
        reserved = res[3]
        header_extensions = res[4:header_size * 4]
        payload = res[header_size * 4:]
        # print(f"            Protocol version: {protocol_version:#x} - version {protocol_version}")
        # print(f"                 Header size: {header_size:#x} - {header_size * 4} bytes ")
        # print(f"                Message type: {message_type:#x} - {cls.MESSAGE_TYPES[message_type]}")
        # print(
        #     f" Message type specific flags: {message_type_specific_flags:#x} - {cls.MESSAGE_TYPE_SPECIFIC_FLAGS[message_type_specific_flags]}")
        # print(
        #     f"Message serialization method: {serialization_method:#x} - {cls.MESSAGE_SERIALIZATION_METHODS[serialization_method]}")
        # print(f"         Message compression: {message_compression:#x} - {cls.MESSAGE_COMPRESSIONS[message_compression]}")
        # print(f"                    Reserved: {reserved:#04x}")
        # if header_size != 1:
        #     print(f"           Header extensions: {header_extensions}")
        if message_type == 0xb:  # audio-only server response
            if message_type_specific_flags == 0:  # no sequence number as ACK
                # print("                Payload size: 0")
                yield False
            else:
                sequence_number = int.from_bytes(payload[:4], "big", signed=True)
                # payload_size = int.from_bytes(payload[4:8], "big", signed=False)
                payload = payload[8:]
                # print(f"             Sequence number: {sequence_number}")
                # print(f"                Payload size: {payload_size} bytes")
            yield payload
            if sequence_number < 0:
                yield True
            else:
                yield False
        elif message_type == 0xf:
            code = int.from_bytes(payload[:4], "big", signed=False)
            msg_size = int.from_bytes(payload[4:8], "big", signed=False)
            error_msg = payload[8:]
            if message_compression == 1:
                error_msg = gzip.decompress(error_msg)
            error_msg = str(error_msg, "utf-8")
            print(f"          Error message code: {code}")
            print(f"          Error message size: {msg_size} bytes")
            print(f"               Error message: {error_msg}")
            yield True
        elif message_type == 0xc:
            # msg_size = int.from_bytes(payload[:4], "big", signed=False)
            payload = payload[4:]
            if message_compression == 1:
                payload = gzip.decompress(payload)
            print(f"            Frontend message: {payload}")
        else:
            # print("undefined message type!")
            yield True