from django.db import models


class Recommendation(models.Model):
    customer_id = models.IntegerField()
    book_ids = models.JSONField(default=list)
    generated_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Recommendation(customer_id={self.customer_id})"
