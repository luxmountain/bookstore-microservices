from django.db import models


class Book(models.Model):
    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.IntegerField()
    catalog_id = models.IntegerField(null=True, blank=True)
    image_url = models.URLField(max_length=500, blank=True, default='')

    def __str__(self):
        return self.title
