FROM python:3.12-slim

WORKDIR /srv
COPY app/ app/
ENV SHOP_ADMIN_PASSWORD=bluebird
RUN pip install flask==3.1.2 gunicorn==23.0.0 pyyaml==6.0.3 lxml==6.0.2 defusedxml==0.7.1 pyjwt==2.10.1

USER nobody
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "app.settings_form:app"]
