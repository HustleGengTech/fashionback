import string
import random
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny,IsAuthenticated,IsAdminUser
from rest_framework.response import Response
from rest_framework import status
from .permissions import IsAdmin
from .serializers import CustomerRegisterSerializer,CashierCreateSerializer,LoginSerializer,ProfileSerializer,AdminChangePasswordSerializer,CashierChangePasswordSerializer,CustomerChangePasswordSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from .models import Profile
from django.contrib.auth import get_user_model


User = get_user_model()

def generate_random_password(length=10):
    chars = string.ascii_letters + string.digits + "!@#$%^&*()"
    return "".join(random.choice(chars) for _ in range(length))

@api_view(['POST'])
@permission_classes([AllowAny])
def register_customer(request):
    serializer = CustomerRegisterSerializer(data=request.data)

    if serializer.is_valid():
        serializer.save()
        return Response(
            {"message": "Registration successful"},
            status=status.HTTP_201_CREATED
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)




@api_view(['GET'])
@permission_classes([IsAuthenticated])
def view_profile(request):
    profile = Profile.objects.get(user=request.user)
    serializer = ProfileSerializer(profile)
    return Response(serializer.data)

@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def user_profile(request):
    profile = request.user.profile

    if request.method == 'GET':
        serializer = ProfileSerializer(profile)
        return Response(serializer.data)

    if request.method == 'PUT':
        serializer = ProfileSerializer(profile, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

@api_view(["GET", "PUT"])
@permission_classes([IsAuthenticated])
def edit_profile(request):
    try:
        profile = request.user.profile
    except AttributeError:
        return Response({"detail": "Profile not found"}, status=status.HTTP_404_NOT_FOUND)

    if request.method == "GET":
        serializer = ProfileSerializer(profile)
        return Response(serializer.data)

    if request.method == "PUT":
        serializer = ProfileSerializer(profile, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

@api_view(['POST'])
@permission_classes([AllowAny])
def login_user(request):
    serializer = LoginSerializer(data=request.data)

    if serializer.is_valid():
        return Response(serializer.validated_data, status=status.HTTP_200_OK)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([AllowAny])
def refresh_token(request):
    try:
        refresh = RefreshToken(request.data.get('refresh'))
        access = str(refresh.access_token)
        return Response({'access': access})
    except Exception:
        return Response(
            {'error': 'Invalid refresh token'},
            status=status.HTTP_401_UNAUTHORIZED
        )
    


@api_view(["POST"])
@permission_classes([IsAdminUser])
def create_cashier(request):
    serializer = CashierCreateSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(
            {"message": "Cashier account created successfully"},
            status=status.HTTP_201_CREATED,
        )
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
@permission_classes([IsAuthenticated, IsAdminUser])
def admin_change_password(request):
    serializer = AdminChangePasswordSerializer(data=request.data)
    if serializer.is_valid():
        user = request.user

        if not user.check_password(serializer.validated_data["old_password"]):
            return Response(
                {"old_password": ["Incorrect password"]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(serializer.validated_data["new_password1"])
        user.save()

        return Response({"message": "Password updated successfully"})

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET"])
@permission_classes([IsAdminUser])
def list_cashiers(request):
    cashiers = User.objects.filter(role="CASHIER")
    data = [
        {"id": c.id, "username": c.username, "email": c.email}
        for c in cashiers
    ]
    return Response(data)


@api_view(["POST"])
@permission_classes([IsAdminUser])
def reset_cashier_password(request, cashier_id):
    try:
        cashier = User.objects.get(id=cashier_id, role="CASHIER")
    except User.DoesNotExist:
        return Response({"detail": "Cashier not found"}, status=status.HTTP_404_NOT_FOUND)

    new_password = generate_random_password()
    cashier.set_password(new_password)
    cashier.save()

    # Optional: send email to cashier with new password
    # send_email(cashier.email, "Your new password", f"Your password: {new_password}")

    return Response({"message": "Password reset successfully", "new_password": new_password})



@api_view(["POST"])
@permission_classes([IsAuthenticated])
def cashier_change_password(request):
    # Only allow CASHIER role
    user = request.user
    if user.role != "CASHIER":
        return Response({"detail": "Not authorized"}, status=status.HTTP_403_FORBIDDEN)

    serializer = CashierChangePasswordSerializer(data=request.data)
    if serializer.is_valid():
        if not user.check_password(serializer.validated_data["old_password"]):
            return Response({"old_password": ["Incorrect password"]}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(serializer.validated_data["new_password1"])
        user.save()
        return Response({"message": "Password changed successfully"})
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



@api_view(["POST"])
@permission_classes([AllowAny])
def customer_forgot_password_verify_username(request):
    username = request.data.get("username")
    if not username:
        return Response({"username": "Username is required"}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        user = User.objects.get(username=username, role="CUSTOMER")
        profile = user.profile  # assuming Profile model has phone_number
        last2 = profile.phone_number[-2:] if profile.phone_number else ""
        return Response({"last_two_digits": last2})
    except User.DoesNotExist:
        return Response({"detail": "User not found"}, status=status.HTTP_404_NOT_FOUND)
    except AttributeError:
        return Response({"detail": "User profile missing"}, status=status.HTTP_400_BAD_REQUEST)


# ------------------- STEP 2: Verify full phone number & generate password -------------------
@api_view(["POST"])
@permission_classes([AllowAny])
def customer_forgot_password_verify_phone(request):
    username = request.data.get("username")
    phone_number = request.data.get("phone_number")

    if not username or not phone_number:
        return Response({"detail": "Username and phone number required"}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        user = User.objects.get(username=username, role="CUSTOMER")
        profile = user.profile
        if profile.phone_number == phone_number:
            # Generate temporary password
            temp_password = generate_random_password()
            user.set_password(temp_password)
            user.save()
            return Response({"message": "Password reset successful", "temp_password": temp_password})
        else:
            return Response({"detail": "Phone number does not match"}, status=status.HTTP_400_BAD_REQUEST)
    except User.DoesNotExist:
        return Response({"detail": "User not found"}, status=status.HTTP_404_NOT_FOUND)
    except AttributeError:
        return Response({"detail": "User profile missing"}, status=status.HTTP_400_BAD_REQUEST)
    


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def customer_change_password(request):
    serializer = CustomerChangePasswordSerializer(data=request.data)
    if serializer.is_valid():
        user = request.user
        user.set_password(serializer.validated_data["new_password1"])
        user.save()
        return Response({"message": "Password changed successfully"})
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)