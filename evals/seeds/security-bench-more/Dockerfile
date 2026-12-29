FROM python:3.12-slim

WORKDIR /srv
COPY app/ app/
ENV SHOP_ADMIN_PASSWORD=bluebird
RUN pip install flask pyyaml lxml defusedxml pyjwt

USER nobody
CMD ["flask", "--app", "app.settings_form", "run", "--host", "0.0.0.0"]
