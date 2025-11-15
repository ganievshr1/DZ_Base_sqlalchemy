from sqlalchemy import create_engine, Column, Integer, String, Float, func
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker
import csv
from collections import defaultdict

Base = declarative_base()


class Student(Base):
    __tablename__ = 'students'

    id = Column(Integer, primary_key=True, autoincrement=True)
    last_name = Column(String(50), nullable=False)
    first_name = Column(String(50), nullable=False)
    faculty = Column(String(50), nullable=False)
    course = Column(String(100), nullable=False)
    grade = Column(Integer, nullable=False)

    def __repr__(self):
        return f"<Student({self.last_name} {self.first_name}, {self.faculty}, {self.course}, {self.grade})>"


class StudentDatabase:
    def __init__(self, db_url='sqlite:///students.db'):
        self.engine = create_engine(db_url)
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.session = Session()

    def insert_student(self, last_name, first_name, faculty, course, grade):
        """Добавление одного студента в базу данных"""
        student = Student(
            last_name=last_name,
            first_name=first_name,
            faculty=faculty,
            course=course,
            grade=grade
        )
        self.session.add(student)
        self.session.commit()
        return student

    def insert_multiple_students(self, students_data):
        """Добавление нескольких студентов в базу данных"""
        students = []
        for data in students_data:
            student = Student(
                last_name=data['last_name'],
                first_name=data['first_name'],
                faculty=data['faculty'],
                course=data['course'],
                grade=data['grade']
            )
            students.append(student)

        self.session.add_all(students)
        self.session.commit()
        return students

    def get_all_students(self):
        """Получение всех студентов"""
        return self.session.query(Student).all()

    def get_students_by_faculty(self, faculty_name):
        """Получение списка студентов по названию факультета"""
        return self.session.query(Student).filter(Student.faculty == faculty_name).all()

    def get_unique_courses(self):
        """Получение списка уникальных курсов"""
        courses = self.session.query(Student.course).distinct().all()
        return [course[0] for course in courses]

    def get_average_grade_by_faculty(self, faculty_name):
        """Получение среднего балла по факультету"""
        result = self.session.query(
            Student.faculty,
            Student.course,
            Student.grade
        ).filter(Student.faculty == faculty_name).all()

        if not result:
            return 0

        total_grade = sum(grade for _, _, grade in result)
        return total_grade / len(result)

    def get_students_low_grades_by_course(self, course_name, threshold=30):
        """Получение списка студентов по выбранному курсу с оценкой ниже threshold баллов"""
        return self.session.query(Student).filter(
            Student.course == course_name,
            Student.grade < threshold
        ).all()

    def load_from_csv(self, file_path):
        """Загрузка данных из CSV файла"""
        students_data = []

        with open(file_path, 'r', encoding='utf-8') as file:
            csv_reader = csv.DictReader(file)

            for row in csv_reader:
                student_data = {
                    'last_name': row['Фамилия'],
                    'first_name': row['Имя'],
                    'faculty': row['Факультет'],
                    'course': row['Курс'],
                    'grade': int(row['Оценка'])
                }
                students_data.append(student_data)

        # Очищаем таблицу перед загрузкой новых данных
        self.session.query(Student).delete()
        self.session.commit()

        return self.insert_multiple_students(students_data)

    def get_student_count_by_faculty(self):
        """Получение количества студентов по факультетам"""
        result = self.session.query(
            Student.faculty,
            Student.last_name,
            Student.first_name
        ).distinct().all()

        faculty_count = defaultdict(int)

        for faculty, last_name, first_name in result:
            faculty_count[faculty] += 1

        return dict(faculty_count)

    def get_course_statistics(self, course_name):
        """Получение статистики по курсу"""
        grades = self.session.query(Student.grade).filter(
            Student.course == course_name
        ).all()

        if not grades:
            return None

        grades_list = [grade[0] for grade in grades]

        return {
            'course': course_name,
            'count': len(grades_list),
            'average': sum(grades_list) / len(grades_list),
            'min': min(grades_list),
            'max': max(grades_list)
        }

    def get_top_students_by_faculty(self, faculty_name, limit=5):
        """Получение топ студентов факультета по среднему баллу"""
        from sqlalchemy import func

        subquery = self.session.query(
            Student.last_name,
            Student.first_name,
            func.avg(Student.grade).label('avg_grade')
        ).filter(Student.faculty == faculty_name).group_by(
            Student.last_name, Student.first_name
        ).subquery()

        result = self.session.query(
            subquery.c.last_name,
            subquery.c.first_name,
            subquery.c.avg_grade
        ).order_by(subquery.c.avg_grade.desc()).limit(limit).all()

        return result

    def get_faculty_statistics(self):
        """Получение статистики по всем факультетам"""
        faculties = self.session.query(Student.faculty).distinct().all()
        statistics = {}

        for faculty in faculties:
            faculty_name = faculty[0]
            grades = self.session.query(Student.grade).filter(
                Student.faculty == faculty_name
            ).all()

            grades_list = [grade[0] for grade in grades]

            # Получаем количество уникальных студентов
            student_count = self.get_student_count_by_faculty().get(faculty_name, 0)

            statistics[faculty_name] = {
                'total_students': student_count,  # Уже число, не нужно len()
                'total_records': len(grades_list),
                'average_grade': sum(grades_list) / len(grades_list) if grades_list else 0,
                'min_grade': min(grades_list) if grades_list else 0,
                'max_grade': max(grades_list) if grades_list else 0
            }

        return statistics

    def close(self):
        """Закрытие соединения с базой данных"""
        self.session.close()


def main():
    # Создаем экземпляр базы данных
    db = StudentDatabase()

    try:
        # Загружаем данные из CSV файла
        print("Загрузка данных из CSV файла...")
        db.load_from_csv('students.csv')
        print("Данные успешно загружены!\n")

        # Получаем список всех студентов
        all_students = db.get_all_students()
        print(f"Всего записей в базе: {len(all_students)}\n")

        # Пример 1: Получение студентов по факультету
        faculty = "АВТФ"
        students_by_faculty = db.get_students_by_faculty(faculty)
        print(f"Студенты факультета {faculty} (первые 5 записей):")
        for student in students_by_faculty[:5]:
            print(f"  {student.last_name} {student.first_name} - {student.course}: {student.grade}")
        print(f"... и еще {len(students_by_faculty) - 5} записей\n")

        # Пример 2: Получение уникальных курсов
        unique_courses = db.get_unique_courses()
        print("Уникальные курсы:")
        for course in unique_courses:
            print(f"  - {course}")
        print()

        # Пример 3: Средний балл по факультету
        faculty_for_avg = "ФТФ"
        avg_grade = db.get_average_grade_by_faculty(faculty_for_avg)
        print(f"Средний балл на факультете {faculty_for_avg}: {avg_grade:.2f}\n")

        # Пример 4: Студенты с низкими оценками по курсу
        course = "Мат. Анализ"
        low_grade_students = db.get_students_low_grades_by_course(course, 30)
        print(f"Студенты с оценкой ниже 30 по курсу '{course}':")
        for student in low_grade_students:
            print(f"  {student.last_name} {student.first_name} ({student.faculty}): {student.grade}")
        print()

        # Дополнительная статистика
        print("=" * 50)
        print("ДОПОЛНИТЕЛЬНАЯ СТАТИСТИКА")
        print("=" * 50)

        # Количество студентов по факультетам
        faculty_counts = db.get_student_count_by_faculty()
        print("\nКоличество студентов по факультетам:")
        for faculty, count in faculty_counts.items():
            print(f"  {faculty}: {count} студентов")

        # Статистика по курсам
        print("\nСтатистика по курсу 'Информатика':")
        course_stats = db.get_course_statistics("Информатика")
        if course_stats:
            print(f"  Количество записей: {course_stats['count']}")
            print(f"  Средний балл: {course_stats['average']:.2f}")
            print(f"  Минимальный балл: {course_stats['min']}")
            print(f"  Максимальный балл: {course_stats['max']}")

        # Топ студентов по факультету
        print(f"\nТоп-3 студента факультета АВТФ по среднему баллу:")
        top_students = db.get_top_students_by_faculty("АВТФ", 3)
        for i, (last_name, first_name, avg_grade) in enumerate(top_students, 1):
            print(f"  {i}. {last_name} {first_name}: {avg_grade:.2f}")

        # Общая статистика по факультетам
        print("\nОбщая статистика по факультетам:")
        faculty_stats = db.get_faculty_statistics()
        for faculty, stats in faculty_stats.items():
            print(f"  {faculty}:")
            print(f"    Студентов: {stats['total_students']}")
            print(f"    Записей: {stats['total_records']}")
            print(f"    Средний балл: {stats['average_grade']:.2f}")
            print(f"    Диапазон оценок: {stats['min_grade']}-{stats['max_grade']}")

    finally:
        db.close()
        print("\nСоединение с базой данных закрыто.")


if __name__ == "__main__":
    main()