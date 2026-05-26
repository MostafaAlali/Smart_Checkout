from rest_framework import serializers
from .models import Employee, Product, BillFromTheAdmin , BillItem , BillItemForAI , BillFromTheAI
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        data['is_superuser'] = self.user.is_superuser
        data['username'] = self.user.username
        return data

class EmployeeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Employee
        fields = '__all__'

class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = '__all__'



# ==================== For Admin ====================
class BillItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = BillItem
        fields = ['product', 'quantity']

class BillFromAdminSerializer(serializers.ModelSerializer):
    items = BillItemSerializer(many=True)

    class Meta:
        model = BillFromTheAdmin
        fields = ['id', 'employee', 'created_at', 'total_price', 'items']
        read_only_fields = ['total_price']  # لن يتم إدخاله يدويًا

    def create(self, validated_data):
        items_data = validated_data.pop('items')

        # أنشئ الفاتورة بدون total_price مؤقتًا
        bill = BillFromTheAdmin.objects.create(**validated_data, total_price=0)

        total_price = 0
        for item_data in items_data:
            product = item_data['product']
            quantity = item_data['quantity']
            BillItem.objects.create(bill=bill, **item_data)
            total_price += product.price * quantity

        # حدث الـ total_price بعد حسابه
        bill.total_price = total_price
        bill.save()

        return bill


# # ==================== For AI ====================
# class BillItemForAISerializer(serializers.ModelSerializer):
#     # لقبول اسم المنتج عند POST فقط
#     product_name = serializers.SlugRelatedField(
#         source='product',       # مربوط بالحقل product
#         slug_field='name',      # الاسم الذي يرسله AI
#         queryset=Product.objects.all(),
#         write_only=True          # فقط للكتابة، لن يظهر عند GET
#     )

#     class Meta:
#         model = BillItemForAI
#         fields = ['product', 'product_name', 'quantity', 'recognition_confidence']
#         # عند GET سيظهر product كـ ID تلقائيًا

# class BillFromAISerializer(serializers.ModelSerializer):
#     employee_name = serializers.CharField(write_only=True)
#     items = BillItemForAISerializer(many=True)
#     product = serializers.PrimaryKeyRelatedField(read_only=True)
#     class Meta:
#         model = BillFromTheAI
#         fields = ['id', 'employee', 'employee_name', 'Time', 'face_recognition_confidence', 'total_price', 'items']
#         read_only_fields = ['employee', 'total_price']  # total_price يحسب تلقائيًا

#     def create(self, validated_data):
#         items_data = validated_data.pop('items')
#         employee_name = validated_data.pop('employee_name')

#         # تحويل firstname_lastname إلى Employee object
#         try:
#             firstname, lastname = employee_name.split("_")
#             employee = Employee.objects.get(firstname=firstname, lastname=lastname)
#         except ValueError:
#             raise serializers.ValidationError("employee_name must be 'Firstname_Lastname'")
#         except Employee.DoesNotExist:
#             raise serializers.ValidationError(f"Employee '{employee_name}' does not exist")

#         # أنشئ الفاتورة بدون total_price مؤقتًا
#         bill = BillFromTheAI.objects.create(employee=employee, total_price=0, **validated_data)

#         total_price = 0
#         for item_data in items_data:
#             product = item_data['product']
#             quantity = item_data['quantity']
#             recognition_confidence = item_data.get('recognition_confidence', 0)
            
#             # إنشاء عنصر الفاتورة
#             BillItemForAI.objects.create(
#                 bill=bill,
#                 product=product,
#                 quantity=quantity,
#                 recognition_confidence=recognition_confidence
#             )
            
#             # حساب المجموع
#             total_price += product.price * quantity

#         # تحديث total_price بعد الحساب
#         bill.total_price = total_price
#         bill.save()

#         return bill



# ==================== For AI ====================
# class BillItemForAISerializer(serializers.ModelSerializer):
#     # لقبول اسم المنتج عند POST فقط
#     product_name = serializers.SlugRelatedField(
#         source='product',
#         slug_field='name',
#         queryset=Product.objects.all(),
#         write_only=True
#     )
#     product = serializers.PrimaryKeyRelatedField(read_only=True)  # للـ GET يظهر ID

#     class Meta:
#         model = BillItemForAI
#         fields = ['product', 'product_name', 'quantity', 'recognition_confidence']


# class BillFromAISerializer(serializers.ModelSerializer):
#     employee_name = serializers.CharField(write_only=True)
#     items = BillItemForAISerializer(many=True)

#     class Meta:
#         model = BillFromTheAI
#         fields = ['id', 'employee', 'employee_name', 'Time', 'face_recognition_confidence', 'total_price', 'items']
#         read_only_fields = ['employee', 'total_price']  # total_price يحسب تلقائيًا

#     def create(self, validated_data):
#         items_data = validated_data.pop('items')
#         employee_name = validated_data.pop('employee_name')

#         # تحويل firstname_lastname إلى Employee object
#         try:
#             firstname, lastname = employee_name.split("_")
#             employee = Employee.objects.get(firstname=firstname, lastname=lastname)
#         except ValueError:
#             raise serializers.ValidationError("employee_name must be 'Firstname_Lastname'")
#         except Employee.DoesNotExist:
#             raise serializers.ValidationError(f"Employee '{employee_name}' does not exist")

#         # أنشئ الفاتورة بدون total_price مؤقتًا
#         bill = BillFromTheAI.objects.create(employee=employee, total_price=0, **validated_data)

#         total_price = 0
#         for item_data in items_data:
#             product = item_data['product']
#             quantity = item_data['quantity']
#             recognition_confidence = item_data.get('recognition_confidence', 0)
            
#             BillItemForAI.objects.create(
#                 bill=bill,
#                 product=product,
#                 quantity=quantity,
#                 recognition_confidence=recognition_confidence
#             )
            
#             total_price += product.price * quantity

#         bill.total_price = total_price
#         bill.save()

#         return bill
# #______________________________________________________________



from django.utils import timezone
from rest_framework import serializers
from .models import BillFromTheAI, BillItemForAI, Employee, Product

def _find_product_by_name(name: str) -> Product:
    if not isinstance(name, str) or not name.strip():
        raise serializers.ValidationError("Item 'name' must be a non-empty string.")
    raw = name.strip()
    # طابق الاسم بدون حساسية حالة
    prod = Product.objects.filter(name__iexact=raw).first()
    if prod:
        return prod
    # محاولة بديلة: تطبيع مبسط
    normalized = raw.lower().replace(" ", "_")
    prod = Product.objects.filter(name__iexact=normalized).first()
    if prod:
        return prod
    raise serializers.ValidationError(f"Product '{raw}' not found.")

class BillItemForAISerializer(serializers.Serializer):
    name = serializers.CharField(write_only=True)
    count = serializers.IntegerField(min_value=1)
    max_confidence = serializers.FloatField(required=False, default=0.0)

class BillFromAISerializer(serializers.ModelSerializer):
    user = serializers.CharField(write_only=True, required=False, allow_blank=True)  # ← اختياري
    time = serializers.DateTimeField(input_formats=["%Y-%m-%d_%H-%M-%S"])
    items = BillItemForAISerializer(many=True, write_only=True, required=False, default=list)  # ← اختياري

    class Meta:
        model = BillFromTheAI
        fields = ["id", "user", "time", "face_confidence", "total_price", "items"]
        read_only_fields = ["total_price", "id"]

    def validate_user(self, value: str):
        """
        يدعم:
          - "Unknown" أو "" → يرجّع None
          - "Firstname_Lastname" → يرجّع Employee
        """
        v = (value or "").strip()
        if not v or v.lower() == "unknown":
            return None
        try:
            first, last = v.split("_", 1)
        except ValueError:
            raise serializers.ValidationError("user must be 'Firstname_Lastname' or 'Unknown'")
        from .models import Employee
        try:
            return Employee.objects.get(firstname=first, lastname=last)
        except Employee.DoesNotExist:
            raise serializers.ValidationError(f"Employee '{v}' does not exist")

    def create(self, validated_data):
        from django.db import transaction
        from django.utils import timezone
        from .models import Product, BillItemForAI

        items_data = validated_data.pop("items", [])
        employee = validated_data.pop("user", None)  # None إذا Unknown

        # اجعل الوقت aware
        dt = validated_data["time"]
        if timezone.is_naive(dt):
            validated_data["time"] = timezone.make_aware(dt)

        # احسب المجموع (قد يبقى 0 لو items=[])
        total = 0.0
        bill_items = []

        # دالة مساعدة مبسطة للعثور على المنتج
        def _find_product_by_name(name: str):
            raw = (name or "").strip()
            if not raw:
                raise serializers.ValidationError("Item 'name' must be non-empty.")
            # جرب مطابقة مباشرة + بدائل بسيطة
            cands = {raw, raw.replace("_", " "), raw.replace("-", " ")}
            for c in cands:
                prod = Product.objects.filter(name__iexact=c).first()
                if prod:
                    return prod
            raise serializers.ValidationError(f"Product '{raw}' not found.")

        for it in items_data:
            prod = _find_product_by_name(it["name"])
            cnt = int(it["count"])
            mxc = float(it.get("max_confidence", 0.0))
            total += float(getattr(prod, "price", 0.0)) * cnt
            bill_items.append((prod, cnt, mxc))

        with transaction.atomic():
            bill = BillFromTheAI.objects.create(user=employee, total_price=total, **validated_data)
            if bill_items:
                BillItemForAI.objects.bulk_create([
                    BillItemForAI(bill=bill, name=prod, count=cnt, max_confidence=mxc)
                    for (prod, cnt, mxc) in bill_items
                ])
        return bill

# سيريالايزرات القراءة (لـ GET)
class BillItemForAIReadSerializer(serializers.ModelSerializer):
    product_id = serializers.IntegerField(source='name.id', read_only=True)
    product_name = serializers.CharField(source='name.name', read_only=True)

    class Meta:
        model = BillItemForAI
        fields = ['product_id', 'product_name', 'count', 'max_confidence']

class BillFromAIReadSerializer(serializers.ModelSerializer):
    employee = serializers.SerializerMethodField()
    employee_lastname = serializers.SerializerMethodField()
    items = BillItemForAIReadSerializer(many=True, read_only=True)

    class Meta:
        model = BillFromTheAI
        fields = ['id', 'employee', 'employee_lastname', 'time', 'face_confidence', 'total_price', 'items']

    def get_employee(self, obj):
        # الاسم الأول أو "Unknown" إذا ما في موظف
        return obj.user.firstname if obj.user else "Unknown"

    def get_employee_lastname(self, obj):
        # الكنية أو "" إذا ما في موظف
        return obj.user.lastname if obj.user else ""
