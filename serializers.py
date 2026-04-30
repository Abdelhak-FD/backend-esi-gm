from rest_framework import serializers
from .models import Project, Material, MaterialRequest ,Student, TeamMembers , Laboratory, MaterialOutput , MaintenanceRecord, MaintenanceAlert , UserRole

class ProjectSerializer(serializers.ModelSerializer):
    
    student_name = serializers.CharField(source='student.name', read_only=True)
    
    class Meta:
        model = Project
        fields = ['id', 'name', 'description', 'student', 'student_name', 'team_members', 'created_at']

class MaterialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Material
        fields = ['id', 'name', 'quantity']

class MaterialRequestSerializer(serializers.ModelSerializer):
    project_name = serializers.CharField(source='project.name', read_only=True)
    
    class Meta:
        model = MaterialRequest
        fields = ['id', 'project', 'project_name', 'items_count', 'status', 'created_at', 'updated_at']



class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = ['id', 'name', 'email']

class TeamMembersSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeamMembers
        fields = ['id', 'name', 'email']

class ProjectSerializer(serializers.ModelSerializer):
    team_members = TeamMembersSerializer(many=True, read_only=True)
    student_name = serializers.CharField(source='student.name', read_only=True)
    
    class Meta:
        model = Project
        fields = ['id', 'name', 'description', 'student', 'student_name', 'team_members', 'created_at']
    
    def create(self, validated_data):
        return Project.objects.create(**validated_data)

class MaterialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Material
        fields = ['id', 'name', 'quantity', 'project']

class MaterialRequestSerializer(serializers.ModelSerializer):
    project_name = serializers.CharField(source='project.name', read_only=True)
    
    class Meta:
        model = MaterialRequest
        fields = ['id', 'project', 'project_name', 'items_count', 'status', 'created_at', 'updated_at']







from rest_framework import serializers
from django.contrib.auth.models import User
from django.contrib.auth import authenticate

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    password2 = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password2', 'first_name', 'last_name']
    
    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError("Passwords don't match")
        return data
    
    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Email already exists")
        return value
    
    def create(self, validated_data):
        validated_data.pop('password2')
        user = User.objects.create_user(**validated_data)
        return user

class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()
    
    def validate(self, data):
        try:
            user = User.objects.get(email=data['email'])
        except User.DoesNotExist:
            raise serializers.ValidationError("Invalid email or password")
        
        user = authenticate(username=user.username, password=data['password'])
        if not user:
            raise serializers.ValidationError("Invalid email or password")
        
        data['user'] = user
        return data
    

class LaboratorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Laboratory
        fields = ['id', 'name', 'code', 'location']

class MaterialOutputSerializer(serializers.ModelSerializer):
    material_name = serializers.CharField(source='material.name', read_only=True)
    laboratory_name = serializers.CharField(source='laboratory.name', read_only=True)
    student_name = serializers.CharField(source='student.name', read_only=True)
    project_name = serializers.CharField(source='project.name', read_only=True)
    transferred_to_name = serializers.CharField(source='transferred_to.name', read_only=True)
    
    class Meta:
        model = MaterialOutput
        fields = [
            'id', 'material', 'material_name', 'quantity',
            'laboratory', 'laboratory_name',
            'student', 'student_name', 'project', 'project_name',
            'transferred_to', 'transferred_to_name',
            'issued_date', 'expected_return_date', 'actual_return_date',
            'status', 'condition', 'notes', 'issued_by', 'returned_to',
            'qr_code', 'created_at', 'updated_at'
        ]


# Add these serializers

class MaintenanceRecordSerializer(serializers.ModelSerializer):
    material_name = serializers.CharField(source='material.name', read_only=True)
    material_category = serializers.CharField(source='material.category', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    maintenance_type_display = serializers.CharField(source='get_maintenance_type_display', read_only=True)
    
    class Meta:
        model = MaintenanceRecord
        fields = '__all__'

class MaintenanceAlertSerializer(serializers.ModelSerializer):
    material_name = serializers.CharField(source='material.name', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    
    class Meta:
        model = MaintenanceAlert
        fields = '__all__'



class UserRoleSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.CharField(source='user.email', read_only=True)
    first_name = serializers.CharField(source='user.first_name', read_only=True)
    last_name = serializers.CharField(source='user.last_name', read_only=True)
    lab_name = serializers.CharField(source='assigned_lab.name', read_only=True, allow_null=True)
    
    class Meta:
        model = UserRole
        fields = ['id', 'user', 'username', 'email', 'first_name', 'last_name', 'role', 'assigned_lab', 'lab_name', 'created_at']

class SuperAdminStatsSerializer(serializers.Serializer):
    total_users = serializers.IntegerField()
    total_laboratories = serializers.IntegerField()
    active_laboratories = serializers.IntegerField()
    total_materials = serializers.IntegerField()
    pending_requests = serializers.IntegerField()
    total_requests = serializers.IntegerField()

class LaboratoryDetailSerializer(serializers.ModelSerializer):
    admin_name = serializers.CharField(source='admin.username', read_only=True, allow_null=True)
    total_materials = serializers.IntegerField(read_only=True)
    active_borrowings = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Laboratory
        fields = ['id', 'name', 'code', 'location', 'capacity', 'admin', 'admin_name', 
                  'description', 'status', 'total_materials', 'active_borrowings', 
                  'created_at', 'updated_at']

class UserListSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    role_display = serializers.SerializerMethodField()
    assigned_lab = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'is_staff', 'is_superuser', 'role', 'role_display', 'assigned_lab', 'date_joined']
    
    def get_role(self, obj):
        try:
            return obj.role.role
        except:
            return 'student'
    
    def get_role_display(self, obj):
        try:
            role_map = {
                'super_admin': 'Super Admin',
                'lab_admin': 'Lab Admin',
                'storekeeper': 'Storekeeper',
                'student': 'Student'
            }
            return role_map.get(obj.role.role, 'Student')
        except:
            return 'Student'
    
    def get_assigned_lab(self, obj):
        try:
            if obj.role.assigned_lab:
                return {
                    'id': obj.role.assigned_lab.id,
                    'name': obj.role.assigned_lab.name
                }
            return None
        except:
            return None

class CreateLaboratorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Laboratory
        fields = ['name', 'code', 'location', 'capacity', 'description', 'status']

class UpdateLaboratorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Laboratory
        fields = ['name', 'code', 'location', 'capacity', 'description', 'status', 'admin']
        extra_kwargs = {
            'code': {'required': False},
            'name': {'required': False},
        }

class AssignLabAdminSerializer(serializers.Serializer):
    user_id = serializers.IntegerField()
    lab_id = serializers.IntegerField()

class CreateSuperAdminSerializer(serializers.Serializer):
    username = serializers.CharField()
    email = serializers.EmailField()
    password = serializers.CharField(min_length=6)
    first_name = serializers.CharField(required=False, allow_blank=True)
    last_name = serializers.CharField(required=False, allow_blank=True)

class UpdateUserRoleSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=['super_admin', 'lab_admin', 'storekeeper', 'student'])
    lab_id = serializers.IntegerField(required=False, allow_null=True)



# Add these serializers

class MaterialSerializer(serializers.ModelSerializer):
    laboratory_name = serializers.CharField(source='laboratory.name', read_only=True, allow_null=True)
    is_low_stock = serializers.BooleanField(read_only=True)
    status_display = serializers.SerializerMethodField()
    
    class Meta:
        model = Material
        fields = ['id', 'name', 'description', 'quantity', 'unit', 'location', 
                  'category', 'laboratory', 'laboratory_name', 'price', 'qr_code', 
                  'status', 'status_display', 'min_stock', 'is_low_stock', 
                  'created_at', 'updated_at']
    
    def get_status_display(self, obj):
        status_map = {
            'available': 'Available',
            'low_stock': 'Low Stock',
            'out_of_stock': 'Out of Stock'
        }
        return status_map.get(obj.status, 'Available')

class CreateMaterialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Material
        fields = ['name', 'description', 'quantity', 'unit', 'location', 
                  'category', 'laboratory', 'price', 'min_stock']

class UpdateMaterialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Material
        fields = ['name', 'description', 'quantity', 'unit', 'location', 
                  'category', 'laboratory', 'price', 'min_stock', 'status']  