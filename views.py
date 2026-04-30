from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.db.models.functions import Coalesce
from django.db import models
from django.shortcuts import get_object_or_404
from .models import User, Student, Project, TeamMembers, Material, MaterialRequest , Laboratory, MaterialOutput , MaintenanceRecord, MaintenanceAlert , UserRole 
from .serializers import (
    StudentSerializer, ProjectSerializer, TeamMembersSerializer, 
    MaterialSerializer, MaterialRequestSerializer , LaboratorySerializer, MaterialOutputSerializer , MaintenanceRecordSerializer, MaintenanceAlertSerializer , SuperAdminStatsSerializer, LaboratoryDetailSerializer, CreateLaboratorySerializer, UpdateLaboratorySerializer, UserListSerializer, AssignLabAdminSerializer, CreateSuperAdminSerializer, UpdateUserRoleSerializer    
)
from django.db.models import Q , Sum , Count
from django.utils import timezone

from django.shortcuts import render

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from .serializers import RegisterSerializer, LoginSerializer
from rest_framework_simplejwt.tokens import RefreshToken






# ==================== LANDING PAGE STATS (Optional) ====================

@api_view(['GET'])
@permission_classes([AllowAny])
def get_system_stats(request):
    """Get system statistics for landing page"""
    from .models import Project, Material, MaterialRequest
    
    stats = {
        'total_projects': Project.objects.count(),
        'total_materials': Material.objects.count(),
        'total_requests': MaterialRequest.objects.count(),
        'active_users': User.objects.count(),
    }
    return Response(stats)







@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    serializer = RegisterSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response({
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name
            },
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            },
            'message': 'registration successful'
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    serializer = LoginSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.validated_data['user']
        
        # Get or create Student profile - NO student_id
        student, created = Student.objects.get_or_create(
            user=user,
            defaults={
                'name': f"{user.first_name} {user.last_name}",
                'email': user.email
            }
        )
        
        refresh = RefreshToken.for_user(user)
        return Response({
            'user': {
                'id': student.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name
            },
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            },
            'message': 'login successful'
        }, status=status.HTTP_200_OK)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)




@api_view(['GET'])
@permission_classes([IsAuthenticated])
def profile(request):
    return Response({
        'user': {
            'id': request.user.id,
            'username': request.user.username,
            'email': request.user.email
        }
    })

@api_view(['POST'])
def logout(request):
    """Logout user (blacklist refresh token)"""
    try:
        refresh_token = request.data.get('refresh_token')
        if refresh_token:
            token = RefreshToken(refresh_token)
            token.blacklist()
        return Response({'message': 'Logged out successfully'}, status=status.HTTP_200_OK)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

# ==================== EXISTING DASHBOARD VIEW ====================

@api_view(['GET'])
def StudentDashboard(request):
    # Get student_id from query parameters
    student_id = request.GET.get('student_id')
    
    # Filter by student if student_id is provided
    if student_id:
        projects = Project.objects.filter(student_id=student_id)
        all_requests = MaterialRequest.objects.filter(project__student_id=student_id)
    else:
        projects = Project.objects.all()
        all_requests = MaterialRequest.objects.all()
    
    project_serializer = ProjectSerializer(projects, many=True)
    
    projects_count = projects.count()
    approved_requests_count = all_requests.filter(status='approved').count()
    pending_requests_count = all_requests.filter(status='pending').count()
    total_requests = all_requests.count()
    materials_count = Material.objects.count()
    
    if student_id:
        recent_projects = Project.objects.filter(student_id=student_id).order_by('-created_at')[:5]
        recent_requests = MaterialRequest.objects.filter(project__student_id=student_id).order_by('-created_at')[:5]
    else:
        recent_projects = Project.objects.all().order_by('-created_at')[:5]
        recent_requests = MaterialRequest.objects.all().order_by('-created_at')[:5]
    
    recent_projects_serializer = ProjectSerializer(recent_projects, many=True)
    recent_requests_serializer = MaterialRequestSerializer(recent_requests, many=True)
    
    data = {
        'stats': {
            'my_projects': projects_count,
            'total_requests': total_requests,
            'browse_materials': materials_count,
            'approved_requests': approved_requests_count,
            'pending_requests': pending_requests_count,
        },
        'projects': project_serializer.data,
        'recent_projects': recent_projects_serializer.data,
        'recent_requests': recent_requests_serializer.data,
    }
    
    return Response(data)

# ==================== NEW CREATE PROJECT VIEWS ====================

@api_view(['POST'])
def create_project(request):
    """Create a new project with team members"""
    try:
        data = request.data
        student_id = data.get('student_id')
        
        if not student_id:
            return Response({'error': 'student_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Get the student
        student = Student.objects.get(id=student_id)
        
        # Create the project
        project = Project.objects.create(
            student=student,
            name=data['name'],
            description=data.get('description', '')
        )
        
        # Add team members if provided
        team_members = data.get('team_members', [])
        for member in team_members:
            TeamMembers.objects.create(
                project=project,
                name=member['name'],
                email=member['email']
            )
        
        serializer = ProjectSerializer(project)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
        
    except Student.DoesNotExist:
        return Response({'error': f'Student with id {student_id} not found'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
def add_team_member(request, project_id):
    """Add a team member to existing project"""
    try:
        project = Project.objects.get(id=project_id)
        
        team_member = TeamMembers.objects.create(
            project=project,
            name=request.data['name'],
            email=request.data['email']
        )
        
        serializer = TeamMembersSerializer(team_member)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
        
    except Project.DoesNotExist:
        return Response({'error': 'Project not found'}, status=status.HTTP_404_NOT_FOUND)
    except KeyError as e:
        return Response({'error': f'Missing field: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['DELETE'])
def delete_team_member(request, project_id, member_id):
    """Delete a team member from project"""
    try:
        team_member = TeamMembers.objects.get(id=member_id, project_id=project_id)
        team_member.delete()
        return Response({'message': 'Team member deleted successfully'}, status=status.HTTP_200_OK)
        
    except TeamMembers.DoesNotExist:
        return Response({'error': 'Team member not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
def get_all_projects(request):
    """Get all projects filtered by student if student_id is provided"""
    student_id = request.GET.get('student_id')
    
    if student_id:
        # Convert to integer and filter
        try:
            student_id = int(student_id)
            projects = Project.objects.filter(student_id=student_id).order_by('-created_at')
        except ValueError:
            projects = Project.objects.none()
    else:
        projects = Project.objects.all().order_by('-created_at')
    
    serializer = ProjectSerializer(projects, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def get_project_details(request, project_id):
    """Get details of a specific project"""
    try:
        project = Project.objects.get(id=project_id)
        serializer = ProjectSerializer(project)
        return Response(serializer.data)
    except Project.DoesNotExist:
        return Response({'error': 'Project not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['PUT'])
def update_project(request, project_id):
    """Update a project"""
    try:
        project = Project.objects.get(id=project_id)
        project.name = request.data.get('name', project.name)
        project.description = request.data.get('description', project.description)
        project.save()
        
        serializer = ProjectSerializer(project)
        return Response(serializer.data)
    except Project.DoesNotExist:
        return Response({'error': 'Project not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['DELETE'])
def delete_project(request, project_id):
    """Delete a project"""
    try:
        project = Project.objects.get(id=project_id)
        project.delete()
        return Response({'message': 'Project deleted successfully'}, status=status.HTTP_200_OK)
    except Project.DoesNotExist:
        return Response({'error': 'Project not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
def get_students(request):
    """Get all students"""
    students = Student.objects.all()
    serializer = StudentSerializer(students, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def get_current_student(request):
    """Get the current logged-in student (for demo, returns first student)"""
    student = Student.objects.first()
    if student:
        serializer = StudentSerializer(student)
        return Response(serializer.data)
    return Response({'error': 'No student found'}, status=status.HTTP_404_NOT_FOUND)



@api_view(['GET', 'POST'])
def material_output_list(request):
    """Get all material outputs or create a new output"""
    if request.method == 'GET':
        # Filter by parameters
        outputs = MaterialOutput.objects.all().order_by('-issued_date')
        
        # Apply filters
        lab_id = request.GET.get('laboratory')
        status_filter = request.GET.get('status')
        search = request.GET.get('search')
        
        if lab_id:
            outputs = outputs.filter(laboratory_id=lab_id)
        if status_filter:
            outputs = outputs.filter(status=status_filter)
        if search:
            outputs = outputs.filter(
                Q(material__name__icontains=search) |
                Q(student__name__icontains=search) |
                Q(project__name__icontains=search) |
                Q(qr_code__icontains=search)
            )
        
        serializer = MaterialOutputSerializer(outputs, many=True)
        return Response(serializer.data)
    
    elif request.method == 'POST':
        serializer = MaterialOutputSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET', 'PUT', 'DELETE'])
def material_output_detail(request, output_id):
    """Get, update or delete a specific material output"""
    try:
        output = MaterialOutput.objects.get(id=output_id)
    except MaterialOutput.DoesNotExist:
        return Response({'error': 'Material output not found'}, status=status.HTTP_404_NOT_FOUND)
    
    if request.method == 'GET':
        serializer = MaterialOutputSerializer(output)
        return Response(serializer.data)
    
    elif request.method == 'PUT':
        serializer = MaterialOutputSerializer(output, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    elif request.method == 'DELETE':
        output.delete()
        return Response({'message': 'Material output deleted successfully'}, status=status.HTTP_204_NO_CONTENT)

@api_view(['POST'])
def return_material(request, output_id):
    """Mark a material as returned"""
    try:
        output = MaterialOutput.objects.get(id=output_id)
        output.status = 'returned'
        output.actual_return_date = timezone.now().date()
        output.returned_to = request.data.get('returned_to', '')
        output.save()
        
        # Update material quantity
        output.material.quantity += output.quantity
        output.material.save()
        
        serializer = MaterialOutputSerializer(output)
        return Response(serializer.data)
    except MaterialOutput.DoesNotExist:
        return Response({'error': 'Material output not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['GET'])
def material_output_stats(request):
    """Get statistics for material outputs"""
    outputs = MaterialOutput.objects.all()
    
    stats = {
        'total_outputs': outputs.count(),
        'borrowed': outputs.filter(status='borrowed').count(),
        'returned': outputs.filter(status='returned').count(),
        'overdue': outputs.filter(status='overdue').count(),
        'transferred': outputs.filter(status='transferred').count(),
        'lost': outputs.filter(status='lost').count(),
        'damaged': outputs.filter(status='damaged').count(),
    }
    
    return Response(stats)

# ==================== MATERIAL VIEWS ====================

@api_view(['GET'])
def get_materials(request):
    """Get all materials"""
    materials = Material.objects.all()
    serializer = MaterialSerializer(materials, many=True)
    return Response(serializer.data)

@api_view(['GET', 'POST'])
def laboratory_list(request):
    """Get all laboratories"""
    if request.method == 'GET':
        laboratories = Laboratory.objects.all()
        serializer = LaboratorySerializer(laboratories, many=True)
        return Response(serializer.data)
    
    elif request.method == 'POST':
        serializer = LaboratorySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    





# ==================== MAINTENANCE VIEWS ====================

@api_view(['GET'])
def maintenance_stats(request):
    """Get maintenance statistics for dashboard"""
    from datetime import timedelta
    from django.utils import timezone
    
    today = timezone.now().date()
    next_30_days = today + timedelta(days=30)
    
    # Materials needing attention (damaged or poor condition)
    needs_attention = MaterialOutput.objects.filter(
        condition__in=['poor', 'damaged']
    ).values('material').distinct().count()
    
    # Upcoming maintenance in next 30 days
    upcoming_maintenance = MaintenanceRecord.objects.filter(
        next_maintenance_date__lte=next_30_days,
        next_maintenance_date__gte=today,
        status='scheduled'
    ).count()
    
    # Overdue maintenance
    overdue_maintenance = MaintenanceRecord.objects.filter(
        next_maintenance_date__lt=today,
        status='scheduled'
    ).count()
    
    # Total maintenance records
    total_maintenance = MaintenanceRecord.objects.count()
    
    # Maintenance by type
    maintenance_by_type = {
        'preventive': MaintenanceRecord.objects.filter(maintenance_type='preventive').count(),
        'corrective': MaintenanceRecord.objects.filter(maintenance_type='corrective').count(),
        'predictive': MaintenanceRecord.objects.filter(maintenance_type='predictive').count(),
        'emergency': MaintenanceRecord.objects.filter(maintenance_type='emergency').count(),
    }
    
    # Maintenance by status
    maintenance_by_status = {
        'scheduled': MaintenanceRecord.objects.filter(status='scheduled').count(),
        'in_progress': MaintenanceRecord.objects.filter(status='in_progress').count(),
        'completed': MaintenanceRecord.objects.filter(status='completed').count(),
        'overdue': MaintenanceRecord.objects.filter(status='overdue').count(),
    }
    
    data = {
        'needs_attention': needs_attention,
        'upcoming_30_days': upcoming_maintenance,
        'overdue': overdue_maintenance,
        'total': total_maintenance,
        'by_type': maintenance_by_type,
        'by_status': maintenance_by_status,
    }
    
    return Response(data)

@api_view(['GET'])
def maintenance_records(request):
    """Get all maintenance records with filters"""
    records = MaintenanceRecord.objects.all().order_by('-next_maintenance_date')
    
    # Apply filters
    material_id = request.GET.get('material_id')
    maintenance_type = request.GET.get('type')
    status = request.GET.get('status')
    
    if material_id:
        records = records.filter(material_id=material_id)
    if maintenance_type:
        records = records.filter(maintenance_type=maintenance_type)
    if status:
        records = records.filter(status=status)
    
    serializer = MaintenanceRecordSerializer(records, many=True)
    return Response(serializer.data)

@api_view(['GET', 'POST'])
def maintenance_record_detail(request, record_id=None):
    """Get, create, or update maintenance record"""
    
    if request.method == 'POST':
        serializer = MaintenanceRecordSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        record = MaintenanceRecord.objects.get(id=record_id)
    except MaintenanceRecord.DoesNotExist:
        return Response({'error': 'Maintenance record not found'}, status=404)
    
    if request.method == 'GET':
        serializer = MaintenanceRecordSerializer(record)
        return Response(serializer.data)
    
    elif request.method == 'PUT':
        serializer = MaintenanceRecordSerializer(record, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=400)
    
    elif request.method == 'DELETE':
        record.delete()
        return Response({'message': 'Record deleted'}, status=204)

@api_view(['POST'])
def complete_maintenance(request, record_id):
    """Mark maintenance as completed"""
    try:
        record = MaintenanceRecord.objects.get(id=record_id)
        record.status = 'completed'
        record.actual_completion_date = timezone.now().date()
        record.save()
        
        serializer = MaintenanceRecordSerializer(record)
        return Response(serializer.data)
    except MaintenanceRecord.DoesNotExist:
        return Response({'error': 'Record not found'}, status=404)

@api_view(['GET'])
def maintenance_alerts(request):
    """Get all unresolved maintenance alerts"""
    alerts = MaintenanceAlert.objects.filter(is_resolved=False).order_by('-priority', '-created_at')
    serializer = MaintenanceAlertSerializer(alerts, many=True)
    return Response(serializer.data)

@api_view(['POST'])
def resolve_alert(request, alert_id):
    """Resolve a maintenance alert"""
    try:
        alert = MaintenanceAlert.objects.get(id=alert_id)
        alert.is_resolved = True
        alert.resolved_at = timezone.now()
        alert.save()
        return Response({'message': 'Alert resolved'})
    except MaintenanceAlert.DoesNotExist:
        return Response({'error': 'Alert not found'}, status=404)

@api_view(['GET'])
def materials_needing_maintenance(request):
    """Get materials that need maintenance"""
    from datetime import timedelta
    today = timezone.now().date()
    
    # Materials with poor/damaged condition
    damaged_materials = MaterialOutput.objects.filter(
        condition__in=['poor', 'damaged']
    ).select_related('material').values('material__id', 'material__name', 'material__category', 'condition').distinct()
    
    # Materials with upcoming maintenance
    upcoming_maintenance = MaintenanceRecord.objects.filter(
        next_maintenance_date__lte=today + timedelta(days=30),
        status='scheduled'
    ).select_related('material')
    
    data = {
        'damaged_materials': list(damaged_materials),
        'upcoming_maintenance': MaintenanceRecordSerializer(upcoming_maintenance, many=True).data,
    }
    
    return Response(data)

@api_view(['POST'])
def schedule_maintenance(request):
    """Schedule new maintenance"""
    serializer = MaintenanceRecordSerializer(data=request.data)
    if serializer.is_valid():
        record = serializer.save()
        
        # Create alert if maintenance is critical
        if record.maintenance_type == 'emergency':
            MaintenanceAlert.objects.create(
                material=record.material,
                title=f"Emergency Maintenance Required: {record.material.name}",
                message=record.description or f"Emergency maintenance scheduled for {record.next_maintenance_date}",
                priority='critical'
            )
        
        return Response(serializer.data, status=201)
    return Response(serializer.errors, status=400)



# ----------------Super Admin------------------------

# ==================== SUPER ADMIN VIEWS ====================

@api_view(['GET'])
def super_admin_stats(request):
    """Get statistics for super admin dashboard"""
    stats = {
        'total_users': User.objects.count(),
        'total_laboratories': Laboratory.objects.count(),
        'active_laboratories': Laboratory.objects.filter(status='active').count(),
        'total_materials': Material.objects.count(),
        'pending_requests': MaterialRequest.objects.filter(status='pending').count(),
        'total_requests': MaterialRequest.objects.count(),
    }
    serializer = SuperAdminStatsSerializer(stats)
    return Response(serializer.data)

@api_view(['GET'])
def get_all_laboratories(request):
    """Get all laboratories for super admin"""
    laboratories = Laboratory.objects.all()
    serializer = LaboratoryDetailSerializer(laboratories, many=True)
    return Response(serializer.data)

@api_view(['POST'])
def create_laboratory(request):
    """Create a new laboratory"""
    serializer = CreateLaboratorySerializer(data=request.data)
    if serializer.is_valid():
        lab = serializer.save()
        detail_serializer = LaboratoryDetailSerializer(lab)
        return Response(detail_serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['PUT'])
def update_laboratory(request, lab_id):
    """Update laboratory details"""
    try:
        lab = Laboratory.objects.get(id=lab_id)
    except Laboratory.DoesNotExist:
        return Response({'error': 'Laboratory not found'}, status=status.HTTP_404_NOT_FOUND)
    
    serializer = UpdateLaboratorySerializer(lab, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        detail_serializer = LaboratoryDetailSerializer(lab)
        return Response(detail_serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['DELETE'])
def delete_laboratory(request, lab_id):
    """Delete a laboratory"""
    try:
        lab = Laboratory.objects.get(id=lab_id)
        lab.delete()
        return Response({'message': 'Laboratory deleted successfully'})
    except Laboratory.DoesNotExist:
        return Response({'error': 'Laboratory not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['GET'])
def get_all_users(request):
    """Get all users with their roles"""
    users = User.objects.all().order_by('-date_joined')
    serializer = UserListSerializer(users, many=True)
    return Response(serializer.data)

@api_view(['POST'])
def assign_lab_admin(request):
    """Assign a user as lab admin for a specific lab"""
    serializer = AssignLabAdminSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    user_id = serializer.validated_data['user_id']
    lab_id = serializer.validated_data['lab_id']
    
    try:
        user = User.objects.get(id=user_id)
        lab = Laboratory.objects.get(id=lab_id)
        
        role, created = UserRole.objects.get_or_create(user=user)
        role.role = 'lab_admin'
        role.assigned_lab = lab
        role.save()
        
        lab.admin = user
        lab.save()
        
        return Response({'message': 'Lab admin assigned successfully'})
    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
    except Laboratory.DoesNotExist:
        return Response({'error': 'Laboratory not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['POST'])
def create_super_admin(request):
    """Create a super admin user"""
    serializer = CreateSuperAdminSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    username = serializer.validated_data['username']
    email = serializer.validated_data['email']
    password = serializer.validated_data['password']
    first_name = serializer.validated_data.get('first_name', '')
    last_name = serializer.validated_data.get('last_name', '')
    
    if User.objects.filter(username=username).exists():
        return Response({'error': 'Username already exists'}, status=status.HTTP_400_BAD_REQUEST)
    
    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
        is_staff=True,
        is_superuser=True
    )
    
    role = UserRole.objects.create(user=user, role='super_admin')
    
    return Response({
        'message': 'Super admin created successfully',
        'user': UserListSerializer(user).data
    }, status=status.HTTP_201_CREATED)

@api_view(['DELETE'])
def delete_user(request, user_id):
    """Delete a user"""
    try:
        user = User.objects.get(id=user_id)
        # Don't allow deleting super admin if it's the last one
        try:
            if user.role.role == 'super_admin' and UserRole.objects.filter(role='super_admin').count() == 1:
                return Response({'error': 'Cannot delete the last super admin'}, status=status.HTTP_400_BAD_REQUEST)
        except:
            pass
        user.delete()
        return Response({'message': 'User deleted successfully'})
    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

@api_view(['PUT'])
def update_user_role(request, user_id):
    """Update user role"""
    serializer = UpdateUserRoleSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        user = User.objects.get(id=user_id)
        new_role = serializer.validated_data['role']
        lab_id = serializer.validated_data.get('lab_id')
        
        role, created = UserRole.objects.get_or_create(user=user)
        role.role = new_role
        
        if new_role == 'lab_admin' and lab_id:
            try:
                lab = Laboratory.objects.get(id=lab_id)
                role.assigned_lab = lab
                lab.admin = user
                lab.save()
            except Laboratory.DoesNotExist:
                return Response({'error': 'Laboratory not found'}, status=status.HTTP_404_NOT_FOUND)
        else:
            role.assigned_lab = None
            # Remove as lab admin if exists
            lab = Laboratory.objects.filter(admin=user).first()
            if lab:
                lab.admin = None
                lab.save()
        
        role.save()
        
        return Response({
            'message': f'User role updated to {new_role}',
            'user': UserListSerializer(user).data
        })
    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
    


# ==================== STOREKEEPER DASHBOARD VIEWS ====================

# ==================== STOREKEEPER DASHBOARD VIEWS ====================

@api_view(['GET'])
def storekeeper_stats(request):
    """Get statistics for storekeeper dashboard"""
    materials = Material.objects.all()
    
    # Calculate total materials (sum of quantities)
    total_materials = materials.aggregate(total=Coalesce(Sum('quantity'), 0))['total']
    
    # Available items (quantity > 0)
    available_items = materials.filter(quantity__gt=0).count()
    
    # Low stock alerts (quantity <= min_stock or <= 10 if no min_stock)
    low_stock_alerts = 0
    for material in materials:
        threshold = material.min_stock if material.min_stock else 10
        if material.quantity <= threshold:
            low_stock_alerts += 1
    
    # Needs maintenance (materials in poor/damaged condition)
    needs_maintenance = MaterialOutput.objects.filter(
        condition__in=['poor', 'damaged'],
        status='borrowed'
    ).values('material').distinct().count()
    
    stats = {
        'total_materials': total_materials,
        'available_items': available_items,
        'low_stock_alerts': low_stock_alerts,
        'needs_maintenance': needs_maintenance,
    }
    return Response(stats)


@api_view(['GET'])
def storekeeper_materials(request):
    """Get all materials for storekeeper with filters"""
    materials = Material.objects.all().order_by('name')
    
    # Apply filters
    category = request.GET.get('category')
    laboratory_id = request.GET.get('laboratory')
    status_filter = request.GET.get('status')
    search = request.GET.get('search')
    
    if category:
        materials = materials.filter(category=category)
    if laboratory_id:
        materials = materials.filter(laboratory_id=laboratory_id)
    if status_filter:
        materials = materials.filter(status=status_filter)
    if search:
        materials = materials.filter(
            Q(name__icontains=search) |
            Q(description__icontains=search) |
            Q(category__icontains=search)
        )
    
    serializer = MaterialSerializer(materials, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def storekeeper_material_detail(request, material_id):
    """Get detailed information about a specific material"""
    try:
        material = Material.objects.get(id=material_id)
    except Material.DoesNotExist:
        return Response({'error': 'Material not found'}, status=status.HTTP_404_NOT_FOUND)
    
    # Get current borrowings of this material
    current_borrowings = MaterialOutput.objects.filter(
        material=material,
        status__in=['borrowed', 'overdue']
    ).count()
    
    # Get total output history
    total_borrowed = MaterialOutput.objects.filter(material=material).count()
    
    # Get total quantity returned
    total_returned = MaterialOutput.objects.filter(
        material=material,
        status='returned'
    ).count()
    
    # Get maintenance records
    maintenance_records = MaintenanceRecord.objects.filter(material=material)
    
    # Get current borrowers
    current_borrowers = MaterialOutput.objects.filter(
        material=material,
        status__in=['borrowed', 'overdue']
    ).select_related('student', 'project')
    
    borrowers_data = []
    for borrow in current_borrowers:
        borrowers_data.append({
            'student_name': borrow.student.name if borrow.student else 'Unknown',
            'project_name': borrow.project.name if borrow.project else 'N/A',
            'borrowed_date': borrow.issued_date,
            'expected_return': borrow.expected_return_date,
            'quantity': borrow.quantity,
            'status': borrow.status
        })
    
    data = {
        'material': MaterialSerializer(material).data,
        'current_borrowings': current_borrowings,
        'total_borrowed': total_borrowed,
        'total_returned': total_returned,
        'current_borrowers': borrowers_data,
        'maintenance_records': MaintenanceRecordSerializer(maintenance_records, many=True).data
    }
    return Response(data)


@api_view(['POST'])
def create_material(request):
    """Create a new material"""
    serializer = MaterialSerializer(data=request.data)
    if serializer.is_valid():
        material = serializer.save()
        return Response(MaterialSerializer(material).data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PUT'])
def update_material(request, material_id):
    """Update material details"""
    try:
        material = Material.objects.get(id=material_id)
    except Material.DoesNotExist:
        return Response({'error': 'Material not found'}, status=status.HTTP_404_NOT_FOUND)
    
    serializer = MaterialSerializer(material, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['DELETE'])
def delete_material(request, material_id):
    """Delete a material"""
    try:
        material = Material.objects.get(id=material_id)
        # Check if material has any active borrowings
        active_borrowings = MaterialOutput.objects.filter(
            material=material,
            status__in=['borrowed', 'overdue']
        ).exists()
        
        if active_borrowings:
            return Response({
                'error': 'Cannot delete material with active borrowings'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        material.delete()
        return Response({'message': 'Material deleted successfully'})
    except Material.DoesNotExist:
        return Response({'error': 'Material not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
def get_material_categories(request):
    """Get all unique material categories"""
    categories = Material.objects.values_list('category', flat=True).distinct()
    return Response([c for c in categories if c])


@api_view(['GET'])
def low_stock_materials(request):
    """Get all materials with low stock"""
    materials = Material.objects.all()
    low_stock = []
    for material in materials:
        threshold = material.min_stock if material.min_stock else 10
        if material.quantity <= threshold:
            low_stock.append(material)
    
    serializer = MaterialSerializer(low_stock, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def materials_by_category(request):
    """Get materials grouped by category"""
    categories = Material.objects.values_list('category', flat=True).distinct()
    result = {}
    
    for category in categories:
        if category:
            materials = Material.objects.filter(category=category)
            result[category] = {
                'count': materials.count(),
                'total_quantity': sum(m.quantity for m in materials),
                'materials': MaterialSerializer(materials, many=True).data
            }
    
    return Response(result)


@api_view(['GET'])
def storekeeper_dashboard_summary(request):
    """Get complete dashboard summary for storekeeper"""
    materials = Material.objects.all()
    
    # Statistics
    stats = {
        'total_materials': materials.aggregate(total=Coalesce(Sum('quantity'), 0))['total'],
        'available_items': materials.filter(quantity__gt=0).count(),
        'low_stock_alerts': sum(1 for m in materials if m.quantity <= (m.min_stock if m.min_stock else 10)),
        'needs_maintenance': MaterialOutput.objects.filter(
            condition__in=['poor', 'damaged'],
            status='borrowed'
        ).values('material').distinct().count(),
    }
    
    # Recent materials (last 10 added)
    recent_materials = materials.order_by('-created_at')[:10]
    
    # Materials by category
    categories = {}
    for material in materials:
        if material.category:
            if material.category not in categories:
                categories[material.category] = 0
            categories[material.category] += material.quantity
    
    # Popular materials (most borrowed)
    popular_materials = MaterialOutput.objects.values('material__name', 'material__id').annotate(
        total_borrowed=Count('id')
    ).order_by('-total_borrowed')[:5]
    
    return Response({
        'stats': stats,
        'recent_materials': MaterialSerializer(recent_materials, many=True).data,
        'categories': categories,
        'total_categories': len(categories),
        'popular_materials': popular_materials,
    })


@api_view(['GET'])
def storekeeper_borrowings(request):
    """Get all current borrowings for storekeeper"""
    borrowings = MaterialOutput.objects.filter(
        status__in=['borrowed', 'overdue']
    ).select_related('material', 'student', 'project', 'laboratory').order_by('-issued_date')
    
    # Apply filters
    material_id = request.GET.get('material_id')
    laboratory_id = request.GET.get('laboratory_id')
    status_filter = request.GET.get('status')
    
    if material_id:
        borrowings = borrowings.filter(material_id=material_id)
    if laboratory_id:
        borrowings = borrowings.filter(laboratory_id=laboratory_id)
    if status_filter:
        borrowings = borrowings.filter(status=status_filter)
    
    data = []
    for borrow in borrowings:
        data.append({
            'id': borrow.id,
            'material_name': borrow.material.name,
            'material_id': borrow.material.id,
            'student_name': borrow.student.name if borrow.student else 'N/A',
            'project_name': borrow.project.name if borrow.project else 'N/A',
            'laboratory': borrow.laboratory.name,
            'quantity': borrow.quantity,
            'issued_date': borrow.issued_date,
            'expected_return_date': borrow.expected_return_date,
            'status': borrow.status,
            'condition': borrow.condition,
        })
    
    return Response(data)


@api_view(['POST'])
def generate_qr_code(request, material_id):
    """Generate QR code for a material"""
    import qrcode
    from io import BytesIO
    import base64
    
    try:
        material = Material.objects.get(id=material_id)
        
        # Create QR code data
        qr_data = f"MAT-{material.id}-{material.name}"
        
        # Generate QR code as base64 string
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(qr_data)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        qr_base64 = base64.b64encode(buffer.getvalue()).decode()
        
        # Update material with QR code identifier
        material.qr_code = qr_data
        material.save()
        
        return Response({
            'qr_code_data': qr_base64,
            'qr_code_text': qr_data,
            'message': 'QR code generated successfully'
        })
    except Material.DoesNotExist:
        return Response({'error': 'Material not found'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def adjust_stock(request, material_id):
    """Adjust material quantity (add or remove)"""
    try:
        material = Material.objects.get(id=material_id)
        adjustment = request.data.get('adjustment', 0)
        reason = request.data.get('reason', '')
        
        new_quantity = material.quantity + adjustment
        if new_quantity < 0:
            return Response({'error': 'Cannot reduce quantity below 0'}, status=status.HTTP_400_BAD_REQUEST)
        
        material.quantity = new_quantity
        material.save()
        
        return Response({
            'message': f'Stock adjusted by {adjustment}',
            'new_quantity': material.quantity,
            'status': material.status
        })
    except Material.DoesNotExist:
        return Response({'error': 'Material not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['POST'])
def add_to_maintenance(request, material_id):
    """Add a material to maintenance"""
    try:
        material = Material.objects.get(id=material_id)
        
        maintenance_data = {
            'material': material.id,
            'maintenance_type': request.data.get('maintenance_type', 'corrective'),
            'description': request.data.get('description', ''),
            'next_maintenance_date': request.data.get('next_maintenance_date'),
            'performed_by': request.data.get('performed_by', ''),
            'cost': request.data.get('cost', None),
        }
        
        serializer = MaintenanceRecordSerializer(data=maintenance_data)
        if serializer.is_valid():
            record = serializer.save()
            
            # Create alert
            MaintenanceAlert.objects.create(
                material=material,
                title=f"Maintenance Required: {material.name}",
                message=request.data.get('description', f"Scheduled maintenance for {material.name}"),
                priority=request.data.get('priority', 'medium')
            )
            
            return Response(MaintenanceRecordSerializer(record).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
    except Material.DoesNotExist:
        return Response({'error': 'Material not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
def inventory_summary(request):
    """Get inventory summary with stock levels and values"""
    materials = Material.objects.all()
    
    inventory = {
        'total_categories': materials.values('category').distinct().count(),
        'total_value': sum((m.price or 0) * m.quantity for m in materials),
        'total_items': materials.count(),
        'categories': {}
    }
    
    for material in materials:
        if material.category:
            if material.category not in inventory['categories']:
                inventory['categories'][material.category] = {
                    'total_quantity': 0,
                    'total_value': 0,
                    'items': []
                }
            inventory['categories'][material.category]['total_quantity'] += material.quantity
            inventory['categories'][material.category]['total_value'] += (material.price or 0) * material.quantity
            inventory['categories'][material.category]['items'].append({
                'id': material.id,
                'name': material.name,
                'quantity': material.quantity,
                'price': material.price,
                'location': material.location,
                'status': material.status
            })
    
    return Response(inventory)
