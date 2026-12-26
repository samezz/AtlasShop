from django.db import models

# Create your models here.
class Category(models.Model):
    name = models.CharField(max_length=50)
    slug = models.SlugField(max_length=50, unique=True)
    description = models.TextField(max_length=255, blank=True)
    cat_image = models.ImageField(upload_to='photos/categories/', blank=True)


# Meta class for the Category model: this is used to change the name of the model in the admin panel.
# it changes the spelling of Categorys to Categories.
    class Meta:
        verbose_name = 'category'
        verbose_name_plural = 'categories'

# __str__ method for the Category model: this is used to return the name of the category.
    def __str__(self):
        return self.name


