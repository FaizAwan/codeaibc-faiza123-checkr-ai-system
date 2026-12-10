import os
import micropip
await micropip.install("sqlalchemy")
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError

from database import db
import models

def create_app():
    app = Flask(__name__)

    # SQLite database file in the project root
    basedir = os.path.abspath(os.path.dirname(__file__))
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'students.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['JSON_SORT_KEYS'] = False

    db.init_app(app)

    # Create tables on first request so the app works out of the box
    with app.app_context():
        db.create_all()

    # ------------------------------------------------------------------
    # Error handlers
    # ------------------------------------------------------------------
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({'error': 'bad request', 'message': str(error.description)}), 400

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'not found', 'message': str(error.description)}), 404

    @app.errorhandler(409)
    def conflict(error):
        return jsonify({'error': 'conflict', 'message': str(error.description)}), 409

    @app.errorhandler(500)
    def server_error(error):
        return jsonify({'error': 'internal server error', 'message': 'Something went wrong.'}), 500

    # ------------------------------------------------------------------
    # Helper: validate JSON payload
    # ------------------------------------------------------------------
    def get_json_or_400():
        data = request.get_json(silent=True)
        if data is None:
            from werkzeug.exceptions import BadRequest
            raise BadRequest('Request body must be valid JSON.')
        return data

    # ------------------------------------------------------------------
    # Students
    # ------------------------------------------------------------------
    @app.route('/api/students', methods=['GET'])
    def list_students():
        students = models.Student.query.order_by(models.Student.id.asc()).all()
        return jsonify([s.to_dict() for s in students]), 200

    @app.route('/api/students', methods=['POST'])
    def create_student():
        data = get_json_or_400()

        # Input validation
        errors = []
        name = data.get('name', '').strip() if isinstance(data.get('name'), str) else ''
        email = data.get('email', '').strip() if isinstance(data.get('email'), str) else ''

        if not name:
            errors.append('name is required')
        if not email:
            errors.append('email is required')
        elif '@' not in email:
            errors.append('email must contain @')

        if errors:
            from werkzeug.exceptions import BadRequest
            raise BadRequest('; '.join(errors))

        # Check for duplicate email
        if models.Student.query.filter_by(email=email).first():
            from werkzeug.exceptions import Conflict
            raise Conflict('A student with this email already exists.')

        student = models.Student(name=name, email=email)
        db.session.add(student)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            from werkzeug.exceptions import Conflict
            raise Conflict('A student with this email already exists.')

        return jsonify(student.to_dict()), 201

    @app.route('/api/students/<int:student_id>', methods=['GET'])
    def get_student(student_id):
        student = models.Student.query.get(student_id)
        if not student:
            from werkzeug.exceptions import NotFound
            raise NotFound('Student not found.')
        return jsonify(student.to_dict()), 200

    @app.route('/api/students/<int:student_id>', methods=['PUT'])
    def update_student(student_id):
        student = models.Student.query.get(student_id)
        if not student:
            from werkzeug.exceptions import NotFound
            raise NotFound('Student not found.')

        data = get_json_or_400()
        name = data.get('name')
        email = data.get('email')

        if name is not None:
            name = name.strip()
            if not name:
                from werkzeug.exceptions import BadRequest
                raise BadRequest('name cannot be empty.')
            student.name = name

        if email is not None:
            email = email.strip()
            if not email:
                from werkzeug.exceptions import BadRequest
                raise BadRequest('email cannot be empty.')
            elif '@' not in email:
                from werkzeug.exceptions import BadRequest
                raise BadRequest('email must contain @.')

            existing = models.Student.query.filter_by(email=email).first()
            if existing and existing.id != student.id:
                from werkzeug.exceptions import Conflict
                raise Conflict('A student with this email already exists.')
            student.email = email

        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            from werkzeug.exceptions import Conflict
            raise Conflict('A student with this email already exists.')

        return jsonify(student.to_dict()), 200

    @app.route('/api/students/<int:student_id>', methods=['DELETE'])
    def delete_student(student_id):
        student = models.Student.query.get(student_id)
        if not student:
            from werkzeug.exceptions import NotFound
            raise NotFound('Student not found.')

        db.session.delete(student)
        db.session.commit()
        return jsonify({'message': 'Student deleted.'}), 200

    # ------------------------------------------------------------------
    # Courses
    # ------------------------------------------------------------------
    @app.route('/api/courses', methods=['GET'])
    def list_courses():
        courses = models.Course.query.order_by(models.Course.id.asc()).all()
        return jsonify([c.to_dict() for c in courses]), 200

    @app.route('/api/courses', methods=['POST'])
    def create_course():
        data = get_json_or_400()

        title = data.get('title', '').strip() if isinstance(data.get('title'), str) else ''
        if not title:
            from werkzeug.exceptions import BadRequest
            raise BadRequest('title is required')

        if models.Course.query.filter_by(title=title).first():
            from werkzeug.exceptions import Conflict
            raise Conflict('A course with this title already exists.')

        course = models.Course(title=title)
        db.session.add(course)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            from werkzeug.exceptions import Conflict
            raise Conflict('A course with this title already exists.')

        return jsonify(course.to_dict()), 201

    @app.route('/api/courses/<int:course_id>', methods=['GET'])
    def get_course(course_id):
        course = models.Course.query.get(course_id)
        if not course:
            from werkzeug.exceptions import NotFound
            raise NotFound('Course not found.')
        return jsonify(course.to_dict()), 200

    @app.route('/api/courses/<int:course_id>', methods=['PUT'])
    def update_course(course_id):
        course = models.Course.query.get(course_id)
        if not course:
            from werkzeug.exceptions import NotFound
            raise NotFound('Course not found.')

        data = get_json_or_400()
        title = data.get('title')
        if title is not None:
            title = title.strip()
            if not title:
                from werkzeug.exceptions import BadRequest
                raise BadRequest('title cannot be empty.')
            existing = models.Course.query.filter_by(title=title).first()
            if existing and existing.id != course.id:
                from werkzeug.exceptions import Conflict
                raise Conflict('A course with this title already exists.')
            course.title = title

        db.session.commit()
        return jsonify(course.to_dict()), 200

    @app.route('/api/courses/<int:course_id>', methods=['DELETE'])
    def delete_course(course_id):
        course = models.Course.query.get(course_id)
        if not course:
            from werkzeug.exceptions import NotFound
            raise NotFound('Course not found.')

        db.session.delete(course)
        db.session.commit()
        return jsonify({'message': 'Course deleted.'}), 200

    # ------------------------------------------------------------------
    # Enrollments
    # ------------------------------------------------------------------
    @app.route('/api/enrollments', methods=['GET'])
    def list_enrollments():
        enrollments = models.Enrollment.query.order_by(models.Enrollment.id.asc()).all()
        return jsonify([e.to_dict() for e in enrollments]), 200

    @app.route('/api/enrollments', methods=['POST'])
    def create_enrollment():
        data = get_json_or_400()

        student_id = data.get('student_id')
        course_id = data.get('course_id')

        if student_id is None or course_id is None:
            from werkzeug.exceptions import BadRequest
            raise BadRequest('student_id and course_id are required.')

        try:
            student_id = int(student_id)
            course_id = int(course_id)
        except (TypeError, ValueError):
            from werkzeug.exceptions import BadRequest
            raise BadRequest('student_id and course_id must be integers.')

        student = models.Student.query.get(student_id)
        if not student:
            from werkzeug.exceptions import NotFound
            raise NotFound('Student not found.')

        course = models.Course.query.get(course_id)
        if not course:
            from werkzeug.exceptions import NotFound
            raise NotFound('Course not found.')

        # Prevent duplicate enrollment
        existing = models.Enrollment.query.filter_by(
            student_id=student_id, course_id=course_id
        ).first()
        if existing:
            from werkzeug.exceptions import Conflict
            raise Conflict('This student is already enrolled in this course.')

        enrollment = models.Enrollment(student_id=student_id, course_id=course_id)
        db.session.add(enrollment)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            from werkzeug.exceptions import Conflict
            raise Conflict('This student is already enrolled in this course.')

        return jsonify(enrollment.to_dict()), 201

    @app.route('/api/enrollments/<int:enrollment_id>', methods=['DELETE'])
    def delete_enrollment(enrollment_id):
        enrollment = models.Enrollment.query.get(enrollment_id)
        if not enrollment:
            from werkzeug.exceptions import NotFound
            raise NotFound('Enrollment not found.')

        db.session.delete(enrollment)
        db.session.commit()
        return jsonify({'message': 'Enrollment deleted.'}), 200

    # ------------------------------------------------------------------
    # Enrollments for a student (convenience endpoint)
    # ------------------------------------------------------------------
    @app.route('/api/students/<int:student_id>/enrollments', methods=['GET'])
    def student_enrollments(student_id):
        student = models.Student.query.get(student_id)
        if not student:
            from werkzeug.exceptions import NotFound
            raise NotFound('Student not found.')
        return jsonify([e.to_dict() for e in student.enrollments]), 200

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='127.0.0.1', port=5000)