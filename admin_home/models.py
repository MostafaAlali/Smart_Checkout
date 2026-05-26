from django.db import models

# Create your models here.

class Employee(models.Model):
    firstname = models.CharField(max_length=255)
    lastname = models.CharField(max_length=255)
    phone = models.CharField(max_length=255)
    email = models.EmailField(unique=True)  
    def __str__(self):
        return f"{self.firstname} {self.lastname}"


class Product(models.Model):
    name = models.CharField(max_length=255)
    price = models.FloatField()
    image = models.ImageField(upload_to='products/', blank=True, null=True)  

    def __str__(self):
        return self.name



class BillFromTheAdmin(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)  # وقت الإنشاء عند admin
    total_price = models.FloatField()

class BillItem(models.Model):
    bill = models.ForeignKey(BillFromTheAdmin, related_name="items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"

class BillFromTheAI(models.Model):
    user = models.ForeignKey(
        Employee,
        on_delete=models.SET_NULL,  # نخلي الفاتورة تبقى لو انمسح الموظف
        null=True,                  # ← مهم
        blank=True                  # ← مهم
    )
    time = models.DateTimeField()
    face_confidence = models.FloatField()
    total_price = models.FloatField()

# models.py
class BillItemForAI(models.Model):
    bill = models.ForeignKey(BillFromTheAI, related_name="items", on_delete=models.CASCADE)
    name = models.ForeignKey(Product, on_delete=models.CASCADE)
    count = models.PositiveIntegerField()
    max_confidence = models.FloatField()

    def __str__(self):
        return f"{self.name.name} x {self.count}"


class Abuse (models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    employee = models.ForeignKey(Employee , on_delete=models.CASCADE , null=True)
    product = models.ForeignKey(Product , on_delete = models.CASCADE  , null=True)
    description = models.TextField(blank=True, null=True)

    
