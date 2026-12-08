FROM nginx:1.28-alpine

WORKDIR /usr/share/nginx/html
COPY index.html 404.html robots.txt sitemap.xml favicon.svg studio.css studio.js app.js data.js learning.js styles.css og-image.png og-image.svg ./
COPY apps/ ./apps/
COPY assets/ ./assets/
COPY cv/ ./cv/
COPY demo/ ./demo/
COPY downloads/ ./downloads/
COPY projects/ ./projects/
COPY sites/ ./sites/

RUN chmod -R a+rX /usr/share/nginx/html
