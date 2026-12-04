FROM python:3

COPY ./configuration.py /configuration.py
COPY ./jwt_wrapper.py /jwt_wrapper.py
COPY ./courierMain.py /courierMain.py
COPY ./prodavnicaModels.py /prodavnicaModels.py
COPY ./requirements.txt /requirements.txt
COPY ./blockchain_utils.py /blockchain_utils.py
COPY ./OrderContract.sol /OrderContract.sol

RUN pip install -r requirements.txt

ENTRYPOINT [ "python", "courierMain.py" ]