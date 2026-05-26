from django.shortcuts import render

# Create your views here.
from rest_framework.viewsets import ModelViewSet
from .models import Employee, Product, BillFromTheAdmin , BillFromTheAI
from .serializers import EmployeeSerializer, ProductSerializer, CustomTokenObtainPairSerializer , BillFromAISerializer , BillFromAdminSerializer , BillFromAIReadSerializer
from rest_framework.permissions import IsAuthenticated
from .permissions import IsSuperUser , AllowAIPostWithSecret
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework import permissions


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer



class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data["refresh"]
            token = RefreshToken(refresh_token)
            token.blacklist()   # mark token as invalid
            return Response({"message": "Successfully logged out"}, status=status.HTTP_205_RESET_CONTENT)
        except Exception as e:
            return Response({"error": "Invalid token"}, status=status.HTTP_400_BAD_REQUEST)
    
class EmployeeViewSet(ModelViewSet):
    queryset = Employee.objects.all()
    serializer_class = EmployeeSerializer
    permission_classes = [IsSuperUser , IsAuthenticated]

class ProductViewSet(ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer



@api_view(["GET"])
def get_streamlit_url(request):
    """
    API endpoint to return the Streamlit URL
    """
    url = "http://127.0.0.1:8501"  # Streamlit running locally
    return Response({"streamlit_url": url})


class BillFromAdminViewSet(ModelViewSet):
    queryset = BillFromTheAdmin.objects.all()
    serializer_class = BillFromAdminSerializer

class BillFromAIViewSet(ModelViewSet):
    queryset = BillFromTheAI.objects.all().order_by('-time')

    def get_serializer_class(self):
        if self.action in ['list', 'retrieve']:
            return BillFromAIReadSerializer
        return BillFromAISerializer

    def get_permissions(self):
        # POST من AI: اسمح عبر السر
        if self.action == "create":
            return [AllowAIPostWithSecret()]
        # بقية العمليات محمية بالـ JWT الافتراضي
        return [IsAuthenticated()]
# views.py - تعديل AllBillsAPIView
class AllBillsAPIView(APIView):
    def get(self, request):
        admin_bills = BillFromAdminSerializer(
            BillFromTheAdmin.objects.prefetch_related('items__product'),
            many=True
        ).data

        ai_bills = BillFromAIReadSerializer(   # <-- استخدم ReadSerializer
            BillFromTheAI.objects.prefetch_related('items__name'),  # name=Product
            many=True
        ).data

        return Response({
            "admin_bills": admin_bills,
            "ai_bills": ai_bills
        })
