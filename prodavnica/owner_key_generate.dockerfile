FROM python:3

COPY ./owner_key_generate.py /owner_key_generate.py
COPY ./requirements.txt /requirements.txt

RUN pip install -r requirements.txt

ENTRYPOINT [ "python", "owner_key_generate.py" ]