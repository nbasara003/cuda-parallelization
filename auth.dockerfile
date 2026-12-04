FROM python:3

COPY ./configuration.py /configuration.py
COPY ./jwt-wrapper.py /jwt-wrapper.py
COPY ./main.py /main.py
COPY ./models.py /models.py
COPY ./requirements.txt /requirements.txt
COPY ./adminInit.py /adminInit.py

RUN pip install -r requirements.txt

ENTRYPOINT [ "python", "main.py" ]