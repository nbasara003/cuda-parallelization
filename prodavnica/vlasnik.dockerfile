FROM python:3

COPY ./configuration.py /configuration.py
COPY ./jwt_wrapper.py /jwt_wrapper.py
COPY ./vlasnikMain.py /vlasnikMain.py
COPY ./prodavnicaModels.py /prodavnicaModels.py
COPY ./requirements.txt /requirements.txt

RUN pip install -r requirements.txt

ENTRYPOINT [ "python", "vlasnikMain.py" ]