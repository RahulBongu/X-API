import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.Scanner;

public class StudentGradeTracker {

    // ── Student class ────────────────────────────────────────────────────────
    static class Student {
        String name;
        String rollNo;
        ArrayList<Double> grades;
        String[] subjects = {"Math", "Science", "English", "History", "CS"};

        Student(String name, String rollNo, ArrayList<Double> grades) {
            this.name   = name;
            this.rollNo = rollNo;
            this.grades = grades;
        }

        double getAverage() {
            double sum = 0;
            for (double g : grades) sum += g;
            return grades.isEmpty() ? 0 : sum / grades.size();
        }

        double getHighest() {
            return Collections.max(grades);
        }

        double getLowest() {
            return Collections.min(grades);
        }

        String getLetterGrade() {
            double avg = getAverage();
            if (avg >= 90) return "A";
            if (avg >= 80) return "B";
            if (avg >= 70) return "C";
            if (avg >= 60) return "D";
            return "F";
        }

        String getStatus() {
            return getAverage() >= 40 ? "Pass" : "Fail";
        }
    }

    // ── Helpers ──────────────────────────────────────────────────────────────
    static final String[] SUBJECTS = {"Math", "Science", "English", "History", "CS"};

    static final String RESET  = "\u001B[0m";
    static final String BOLD   = "\u001B[1m";
    static final String GREEN  = "\u001B[32m";
    static final String RED    = "\u001B[31m";
    static final String YELLOW = "\u001B[33m";
    static final String CYAN   = "\u001B[36m";
    static final String BLUE   = "\u001B[34m";

    static void printLine(char c, int len) {
        System.out.println(String.valueOf(c).repeat(len));
    }

    static void printHeader(String title) {
        System.out.println();
        printLine('=', 60);
        System.out.println(BOLD + CYAN + "  " + title + RESET);
        printLine('=', 60);
    }

    static double readGrade(Scanner sc, String subject) {
        while (true) {
            System.out.print("  " + subject + " (0-100): ");
            try {
                double g = Double.parseDouble(sc.nextLine().trim());
                if (g >= 0 && g <= 100) return g;
                System.out.println(RED + "  ✗ Must be between 0 and 100." + RESET);
            } catch (NumberFormatException e) {
                System.out.println(RED + "  ✗ Please enter a valid number." + RESET);
            }
        }
    }

    // ── Features ─────────────────────────────────────────────────────────────

    static void addStudent(Scanner sc, ArrayList<Student> students) {
        printHeader("Add New Student");

        System.out.print("  Name     : ");
        String name = sc.nextLine().trim();
        if (name.isEmpty()) { System.out.println(RED + "  ✗ Name cannot be empty." + RESET); return; }

        System.out.print("  Roll No  : ");
        String roll = sc.nextLine().trim();
        if (roll.isEmpty()) { System.out.println(RED + "  ✗ Roll number cannot be empty." + RESET); return; }

        for (Student s : students) {
            if (s.rollNo.equalsIgnoreCase(roll)) {
                System.out.println(RED + "  ✗ Roll number already exists." + RESET);
                return;
            }
        }

        System.out.println("\n  Enter grades for each subject:");
        ArrayList<Double> grades = new ArrayList<>();
        for (String sub : SUBJECTS) grades.add(readGrade(sc, sub));

        students.add(new Student(name, roll, grades));
        System.out.println(GREEN + "\n  ✓ " + name + " added successfully!" + RESET);
    }

    static void viewRoster(ArrayList<Student> students) {
        printHeader("Student Roster");

        if (students.isEmpty()) {
            System.out.println(YELLOW + "  No students found." + RESET);
            return;
        }

        System.out.printf(BOLD + "  %-4s %-20s %-8s", "#", "Name", "Roll");
        for (String s : SUBJECTS) System.out.printf("%-9s", s);
        System.out.printf("%-8s %-6s %-6s%n" + RESET, "Avg", "Grade", "Status");
        printLine('-', 90);

        for (int i = 0; i < students.size(); i++) {
            Student s = students.get(i);
            System.out.printf("  %-4d %-20s %-8s", (i + 1), s.name, s.rollNo);
            for (double g : s.grades) System.out.printf("%-9.1f", g);

            double avg = s.getAverage();
            String grade  = s.getLetterGrade();
            String status = s.getStatus();

            String gradeColor  = grade.equals("A") || grade.equals("B") ? GREEN : grade.equals("F") ? RED : YELLOW;
            String statusColor = status.equals("Pass") ? GREEN : RED;

            System.out.printf("%-8.1f %s%-6s%s %s%-6s%s%n",
                avg, gradeColor, grade, RESET, statusColor, status, RESET);
        }
        printLine('-', 90);
        System.out.printf("  Total students: %s%d%s%n", BOLD, students.size(), RESET);
    }

    static void deleteStudent(Scanner sc, ArrayList<Student> students) {
        printHeader("Delete Student");

        if (students.isEmpty()) { System.out.println(YELLOW + "  No students to delete." + RESET); return; }

        System.out.print("  Enter roll number to delete: ");
        String roll = sc.nextLine().trim();

        for (int i = 0; i < students.size(); i++) {
            if (students.get(i).rollNo.equalsIgnoreCase(roll)) {
                String name = students.get(i).name;
                students.remove(i);
                System.out.println(GREEN + "  ✓ " + name + " removed successfully." + RESET);
                return;
            }
        }
        System.out.println(RED + "  ✗ Roll number not found." + RESET);
    }

    static void searchStudent(Scanner sc, ArrayList<Student> students) {
        printHeader("Search Student");

        System.out.print("  Enter name or roll number: ");
        String query = sc.nextLine().trim().toLowerCase();

        ArrayList<Student> results = new ArrayList<>();
        for (Student s : students)
            if (s.name.toLowerCase().contains(query) || s.rollNo.toLowerCase().contains(query))
                results.add(s);

        if (results.isEmpty()) {
            System.out.println(YELLOW + "  No matching students found." + RESET);
            return;
        }

        for (Student s : results) {
            System.out.println("\n  " + BOLD + s.name + RESET + "  (Roll: " + s.rollNo + ")");
            printLine('-', 40);
            for (int i = 0; i < SUBJECTS.length; i++)
                System.out.printf("  %-10s : %.1f%n", SUBJECTS[i], s.grades.get(i));
            System.out.printf("  %-10s : %.1f%n", "Average", s.getAverage());
            System.out.printf("  %-10s : %.1f%n", "Highest", s.getHighest());
            System.out.printf("  %-10s : %.1f%n", "Lowest",  s.getLowest());
            System.out.printf("  %-10s : %s%s%s%n", "Grade",   GREEN, s.getLetterGrade(), RESET);
            System.out.printf("  %-10s : %s%s%s%n", "Status",
                s.getStatus().equals("Pass") ? GREEN : RED, s.getStatus(), RESET);
        }
    }

    static void showSummaryReport(ArrayList<Student> students) {
        printHeader("Summary Report");

        if (students.isEmpty()) { System.out.println(YELLOW + "  No data available." + RESET); return; }

        // Class-level stats
        double classAvg = 0, classHigh = Double.MIN_VALUE, classLow = Double.MAX_VALUE;
        int passing = 0;
        int[] dist = new int[5]; // A B C D F
        String[] grades = {"A","B","C","D","F"};

        for (Student s : students) {
            double a = s.getAverage();
            classAvg += a;
            if (a > classHigh) classHigh = a;
            if (a < classLow)  classLow  = a;
            if (s.getStatus().equals("Pass")) passing++;
            switch (s.getLetterGrade()) {
                case "A": dist[0]++; break;
                case "B": dist[1]++; break;
                case "C": dist[2]++; break;
                case "D": dist[3]++; break;
                default:  dist[4]++; break;
            }
        }
        classAvg /= students.size();

        System.out.println(BOLD + "  CLASS STATISTICS" + RESET);
        printLine('-', 40);
        System.out.printf("  %-22s : %s%.1f%s%n", "Class average",    CYAN,  classAvg, RESET);
        System.out.printf("  %-22s : %s%.1f%s%n", "Highest average",  GREEN, classHigh, RESET);
        System.out.printf("  %-22s : %s%.1f%s%n", "Lowest average",   RED,   classLow, RESET);
        System.out.printf("  %-22s : %d / %d%n",  "Passing students", passing, students.size());

        // Grade distribution
        System.out.println("\n" + BOLD + "  GRADE DISTRIBUTION" + RESET);
        printLine('-', 40);
        String[] colors = {GREEN, BLUE, YELLOW, YELLOW, RED};
        for (int i = 0; i < grades.length; i++)
            System.out.printf("  Grade %s%-2s%s : %d student(s)%n", colors[i], grades[i], RESET, dist[i]);

        // Subject averages
        System.out.println("\n" + BOLD + "  SUBJECT AVERAGES" + RESET);
        printLine('-', 40);
        for (int i = 0; i < SUBJECTS.length; i++) {
            double sum = 0, hi = Double.MIN_VALUE, lo = Double.MAX_VALUE;
            for (Student s : students) {
                double g = s.grades.get(i);
                sum += g; if (g > hi) hi = g; if (g < lo) lo = g;
            }
            double avg = sum / students.size();
            System.out.printf("  %-10s : avg=%-6.1f  high=%-6.1f  low=%.1f%n", SUBJECTS[i], avg, hi, lo);
        }

        // Top performers
        ArrayList<Student> ranked = new ArrayList<>(students);
        ranked.sort(Comparator.comparingDouble(Student::getAverage).reversed());

        System.out.println("\n" + BOLD + "  TOP PERFORMERS" + RESET);
        printLine('-', 40);
        String[] medals = {"🥇", "🥈", "🥉"};
        for (int i = 0; i < Math.min(3, ranked.size()); i++) {
            Student s = ranked.get(i);
            System.out.printf("  %s %-20s Roll: %-8s Avg: %s%.1f%s%n",
                medals[i], s.name, s.rollNo, GREEN, s.getAverage(), RESET);
        }
    }

    // ── Main ─────────────────────────────────────────────────────────────────

    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        ArrayList<Student> students = new ArrayList<>();

        // Sample data
        students.add(new Student("Aarav Sharma",  "101", new ArrayList<>(java.util.Arrays.asList(88.0, 92.0, 76.0, 81.0, 95.0))));
        students.add(new Student("Priya Patel",   "102", new ArrayList<>(java.util.Arrays.asList(72.0, 65.0, 88.0, 79.0, 70.0))));
        students.add(new Student("Rohit Verma",   "103", new ArrayList<>(java.util.Arrays.asList(55.0, 60.0, 50.0, 48.0, 62.0))));
        students.add(new Student("Sneha Reddy",   "104", new ArrayList<>(java.util.Arrays.asList(95.0, 91.0, 94.0, 90.0, 98.0))));
        students.add(new Student("Kiran Mehta",   "105", new ArrayList<>(java.util.Arrays.asList(40.0, 35.0, 45.0, 38.0, 42.0))));

        System.out.println(BOLD + CYAN);
        System.out.println("  ╔══════════════════════════════════════╗");
        System.out.println("  ║      STUDENT GRADE TRACKER           ║");
        System.out.println("  ║  Subjects: Math, Science, English,   ║");
        System.out.println("  ║           History, CS                ║");
        System.out.println("  ╚══════════════════════════════════════╝");
        System.out.println(RESET);

        while (true) {
            System.out.println("\n" + BOLD + "  MAIN MENU" + RESET);
            printLine('-', 40);
            System.out.println("  1. Add student");
            System.out.println("  2. View roster");
            System.out.println("  3. Search student");
            System.out.println("  4. Delete student");
            System.out.println("  5. Summary report");
            System.out.println("  6. Exit");
            printLine('-', 40);
            System.out.print("  Choose (1-6): ");

            String choice = sc.nextLine().trim();
            switch (choice) {
                case "1": addStudent(sc, students);      break;
                case "2": viewRoster(students);          break;
                case "3": searchStudent(sc, students);   break;
                case "4": deleteStudent(sc, students);   break;
                case "5": showSummaryReport(students);   break;
                case "6":
                    System.out.println(GREEN + "\n  Goodbye! 👋" + RESET);
                    sc.close();
                    return;
                default:
                    System.out.println(RED + "  ✗ Invalid choice. Enter 1-6." + RESET);
            }
        }
    }
}