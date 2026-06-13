from django.db import models

# 輪播圖
class Carousel(models.Model):
    title = models.CharField(max_length=100)
    image = models.ImageField(upload_to='carousel/')
    description = models.TextField()

class Service(models.Model):

    CATEGORY = (
        ('production','生產'),
        ('ecology','生態'),
        ('life','生活'),
    )

    title = models.CharField(max_length=100)
    description = models.TextField()
    image = models.ImageField(upload_to='service/')
    category = models.CharField(max_length=20, choices=CATEGORY)

    def __str__(self):
        return self.title

class Story(models.Model):
    title = models.CharField(max_length=100)
    description = models.TextField()
    image = models.ImageField(upload_to='story/')
    def __str__(self):
        return self.title

class Event(models.Model):
    title = models.CharField(max_length=100)
    description = models.TextField()
    date = models.DateField()
    image = models.ImageField(upload_to='events/')

    def __str__(self):
        return self.title

class Contact(models.Model):
    name = models.CharField(max_length=100)
    organization = models.CharField(max_length=100)
    email = models.EmailField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class USR(models.Model):
    title = models.CharField(max_length=100)
    description = models.TextField()
    image = models.ImageField(upload_to='usr/')
    link = models.URLField()

    def __str__(self):
        return self.title