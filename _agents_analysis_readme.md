Traceback (most recent call last):
  File "<string>", line 1, in <module>
    import sys,json,base64; data=sys.stdin.read().strip(); print(base64.b64decode(data).decode('utf-8'))
                                                                 ~~~~~~~~~~~~~~~~^^^^^^
  File "C:\Python314\Lib\base64.py", line 85, in b64decode
    return binascii.a2b_base64(s, strict_mode=validate)
           ~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^
binascii.Error: Incorrect padding
