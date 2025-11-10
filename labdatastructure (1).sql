-- MySQL dump 10.13  Distrib 8.0.40, for Win64 (x86_64)
--
-- Host: localhost    Database: rxdxadmin
-- ------------------------------------------------------
-- Server version	8.0.40

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `lab_results`
--

DROP TABLE IF EXISTS `lab_results`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `lab_results` (
  `id` int NOT NULL AUTO_INCREMENT,
  `hospital_id` int NOT NULL,
  `unit_id` int NOT NULL,
  `patient_id` varchar(255) NOT NULL,
  `case_id` varchar(255) NOT NULL,
  `patient_name` varchar(255) NOT NULL,
  `patient_age` varchar(255) NOT NULL,
  `patient_gender` varchar(255) NOT NULL,
  `order_id` varchar(255) DEFAULT NULL,
  `temp_order_id` varchar(255) DEFAULT NULL,
  `ordered_by` varchar(255) DEFAULT NULL,
  `test_id` int NOT NULL,
  `test_name` varchar(255) NOT NULL,
  `investigation_id` int NOT NULL,
  `investigation_name` varchar(255) NOT NULL,
  `lab_sub_dept_id` int NOT NULL,
  `lab_sub_dept_name` varchar(255) NOT NULL,
  `specimen_received` varchar(255) DEFAULT NULL,
  `no_of_units_received` varchar(255) DEFAULT NULL,
  `specimen_received_date` date DEFAULT NULL,
  `specimen_received_time` time DEFAULT NULL,
  `barcode` varchar(255) DEFAULT NULL,
  `barcode_compatibility` varchar(255) DEFAULT NULL,
  `parameter_id` int DEFAULT NULL,
  `parameter_name` varchar(255) DEFAULT NULL,
  `min_value` varchar(255) DEFAULT NULL,
  `max_value` varchar(255) DEFAULT NULL,
  `unit` varchar(255) DEFAULT NULL,
  `min_critical` varchar(255) DEFAULT NULL,
  `max_critical` varchar(255) DEFAULT NULL,
  `single_value` varchar(255) DEFAULT NULL,
  `actual_value` varchar(255) DEFAULT NULL,
  `range_interpretation` varchar(255) DEFAULT NULL,
  `test_date` date DEFAULT NULL,
  `test_time` time DEFAULT NULL,
  `status` varchar(255) DEFAULT NULL,
  `createdAt` datetime NOT NULL,
  `updatedAt` datetime NOT NULL,
  `diagnostic_doc_name` varchar(255) DEFAULT NULL,
  `doctor_id` int DEFAULT NULL,
  `laboratory_document` varchar(255) DEFAULT NULL,
  `tat_per_record` varchar(255) DEFAULT NULL,
  `tat_delay` varchar(255) DEFAULT NULL,
  `is_critical` tinyint DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `hospital_id` (`hospital_id`),
  KEY `unit_id` (`unit_id`),
  KEY `test_id` (`test_id`),
  KEY `investigation_id` (`investigation_id`),
  KEY `lab_sub_dept_id` (`lab_sub_dept_id`),
  KEY `parameter_id` (`parameter_id`),
  CONSTRAINT `lab_results_ibfk_43` FOREIGN KEY (`hospital_id`) REFERENCES `hospitals` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `lab_results_ibfk_44` FOREIGN KEY (`unit_id`) REFERENCES `hospital_locations` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `lab_results_ibfk_45` FOREIGN KEY (`test_id`) REFERENCES `laboratory_test_list` (`id`) ON UPDATE CASCADE,
  CONSTRAINT `lab_results_ibfk_46` FOREIGN KEY (`investigation_id`) REFERENCES `laboratory_investigation_list` (`id`) ON UPDATE CASCADE,
  CONSTRAINT `lab_results_ibfk_47` FOREIGN KEY (`lab_sub_dept_id`) REFERENCES `sub_department` (`id`) ON UPDATE CASCADE,
  CONSTRAINT `lab_results_ibfk_48` FOREIGN KEY (`parameter_id`) REFERENCES `laboratory_test_parameters_list` (`id`) ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=289 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `labbilling`
--

DROP TABLE IF EXISTS `labbilling`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `labbilling` (
  `id` int NOT NULL AUTO_INCREMENT,
  `billingId` varchar(255) NOT NULL,
  `patient_id` varchar(255) NOT NULL,
  `department_name` varchar(255) NOT NULL,
  `case_id` varchar(255) NOT NULL,
  `charge_code` varchar(255) DEFAULT NULL,
  `charge_type` varchar(255) DEFAULT NULL,
  `charge_category` varchar(255) DEFAULT NULL,
  `lab_code` varchar(255) DEFAULT NULL,
  `test_code` varchar(255) DEFAULT NULL,
  `test_name` varchar(255) DEFAULT NULL,
  `standard_charges` int DEFAULT NULL,
  `source` varchar(255) NOT NULL,
  `status` varchar(255) NOT NULL,
  `createdAt` datetime DEFAULT NULL,
  `updatedAt` datetime DEFAULT NULL,
  `cgst` int DEFAULT NULL,
  `total_gst` int DEFAULT NULL,
  `sgst` int DEFAULT NULL,
  `discount_percentage` varchar(255) DEFAULT NULL,
  `discount_amt` int DEFAULT NULL,
  `discounted_price` int DEFAULT NULL,
  `balance_amt` int DEFAULT NULL,
  `payment_status` varchar(255) DEFAULT NULL,
  `order_id` varchar(255) DEFAULT NULL,
  `amt_paid` varchar(255) DEFAULT NULL,
  `payment_type` varchar(255) DEFAULT NULL,
  `transaction_id` varchar(255) DEFAULT NULL,
  `temp_order_id` varchar(45) DEFAULT NULL,
  `ordered_by` varchar(45) DEFAULT NULL,
  `test_id` int DEFAULT NULL,
  `investigation_id` int DEFAULT NULL,
  `investigation_name` varchar(45) DEFAULT NULL,
  `lab_sub_dept_id` int DEFAULT NULL,
  `lab_sub_dept_name` varchar(45) DEFAULT NULL,
  `appointment_id` varchar(45) DEFAULT NULL,
  `appointment_date` date DEFAULT NULL,
  `appointment_time` varchar(45) DEFAULT NULL,
  `qty` int DEFAULT NULL,
  `unit` varchar(45) DEFAULT NULL,
  `hospital_id` int NOT NULL,
  `unit_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `billingId` (`billingId`),
  UNIQUE KEY `billingId_2` (`billingId`),
  UNIQUE KEY `billingId_3` (`billingId`),
  UNIQUE KEY `billingId_4` (`billingId`)
) ENGINE=InnoDB AUTO_INCREMENT=734 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `laboratory_investigation_list`
--

DROP TABLE IF EXISTS `laboratory_investigation_list`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `laboratory_investigation_list` (
  `id` int NOT NULL AUTO_INCREMENT,
  `hospital_id` int NOT NULL,
  `unit_id` int NOT NULL,
  `department_id` int NOT NULL,
  `department_name` varchar(255) NOT NULL,
  `sub_department_id` int NOT NULL,
  `sub_department_name` varchar(255) NOT NULL,
  `investigation_name` varchar(255) NOT NULL,
  `investigation_type` varchar(255) DEFAULT NULL,
  `applicable_for_gender` varchar(255) DEFAULT NULL,
  `snomed_ct_code` varchar(255) DEFAULT NULL,
  `snomed_ct_description` varchar(255) DEFAULT NULL,
  `scanned_ct_description` varchar(255) DEFAULT NULL,
  `report_type` varchar(255) DEFAULT NULL,
  `decimal_precision` varchar(255) DEFAULT NULL,
  `precautions` varchar(255) DEFAULT NULL,
  `turn_around_time` time DEFAULT NULL,
  `doctor_required` varchar(255) DEFAULT NULL,
  `outsourced` tinyint(1) DEFAULT NULL,
  `outsourced_vendor_name` varchar(255) DEFAULT NULL,
  `sample_required` varchar(255) DEFAULT NULL,
  `sample_collection_devise` varchar(255) DEFAULT NULL,
  `no_of_units_required` varchar(255) DEFAULT NULL,
  `blood_component` varchar(255) DEFAULT NULL,
  `sample_collection_method` varchar(255) DEFAULT NULL,
  `loinc_lcn` varchar(255) DEFAULT NULL,
  `loinc_name` varchar(255) DEFAULT NULL,
  `instructions` varchar(255) DEFAULT NULL,
  `status` varchar(255) DEFAULT NULL,
  `is_active` tinyint(1) DEFAULT NULL,
  `createdAt` datetime NOT NULL,
  `updatedAt` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `hospital_id` (`hospital_id`),
  KEY `unit_id` (`unit_id`),
  KEY `department_id` (`department_id`),
  KEY `sub_department_id` (`sub_department_id`),
  CONSTRAINT `laboratory_investigation_list_ibfk_5` FOREIGN KEY (`hospital_id`) REFERENCES `hospitals` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `laboratory_investigation_list_ibfk_6` FOREIGN KEY (`unit_id`) REFERENCES `hospital_locations` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `laboratory_investigation_list_ibfk_7` FOREIGN KEY (`department_id`) REFERENCES `departments` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `laboratory_investigation_list_ibfk_8` FOREIGN KEY (`sub_department_id`) REFERENCES `sub_department` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=21 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `laboratory_test_list`
--

DROP TABLE IF EXISTS `laboratory_test_list`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `laboratory_test_list` (
  `id` int NOT NULL AUTO_INCREMENT,
  `hospital_id` int NOT NULL,
  `unit_id` int NOT NULL,
  `department_id` int NOT NULL,
  `department_name` varchar(255) NOT NULL,
  `sub_department_id` int NOT NULL,
  `sub_department_name` varchar(255) NOT NULL,
  `investigation_id` int NOT NULL,
  `investigation_name` varchar(255) NOT NULL,
  `test_name` varchar(255) NOT NULL,
  `status` varchar(255) DEFAULT NULL,
  `is_active` tinyint(1) DEFAULT NULL,
  `createdAt` datetime NOT NULL,
  `updatedAt` datetime NOT NULL,
  `investigation_code` varchar(45) DEFAULT NULL,
  `turn_around_time` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `hospital_id` (`hospital_id`),
  KEY `unit_id` (`unit_id`),
  KEY `department_id` (`department_id`),
  KEY `sub_department_id` (`sub_department_id`),
  KEY `investigation_id` (`investigation_id`),
  CONSTRAINT `laboratory_test_list_ibfk_11` FOREIGN KEY (`hospital_id`) REFERENCES `hospitals` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `laboratory_test_list_ibfk_12` FOREIGN KEY (`unit_id`) REFERENCES `hospital_locations` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `laboratory_test_list_ibfk_13` FOREIGN KEY (`department_id`) REFERENCES `departments` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `laboratory_test_list_ibfk_14` FOREIGN KEY (`sub_department_id`) REFERENCES `sub_department` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `laboratory_test_list_ibfk_15` FOREIGN KEY (`investigation_id`) REFERENCES `laboratory_investigation_list` (`id`) ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=45 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `laboratory_test_parameters_list`
--

DROP TABLE IF EXISTS `laboratory_test_parameters_list`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `laboratory_test_parameters_list` (
  `id` int NOT NULL AUTO_INCREMENT,
  `hospital_id` int NOT NULL,
  `unit_id` int NOT NULL,
  `department_id` int NOT NULL,
  `department_name` varchar(255) NOT NULL,
  `sub_department_id` int NOT NULL,
  `sub_department_name` varchar(255) NOT NULL,
  `investigation_id` int NOT NULL,
  `investigation_name` varchar(255) NOT NULL,
  `test_id` int NOT NULL,
  `test_name` varchar(255) NOT NULL,
  `parameter_name` varchar(255) NOT NULL,
  `min_value` varchar(255) DEFAULT NULL,
  `max_value` varchar(255) DEFAULT NULL,
  `unit` varchar(255) DEFAULT NULL,
  `min_critical` varchar(255) DEFAULT NULL,
  `max_critical` varchar(255) DEFAULT NULL,
  `single_value` varchar(255) DEFAULT NULL,
  `range_interpretiation` varchar(255) DEFAULT NULL,
  `gender` varchar(255) DEFAULT NULL,
  `age_from` varchar(255) DEFAULT NULL,
  `age_to` varchar(255) NOT NULL,
  `status` varchar(255) DEFAULT NULL,
  `is_active` tinyint(1) DEFAULT NULL,
  `createdAt` datetime NOT NULL,
  `updatedAt` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `hospital_id` (`hospital_id`),
  KEY `unit_id` (`unit_id`),
  KEY `department_id` (`department_id`),
  KEY `sub_department_id` (`sub_department_id`),
  KEY `investigation_id` (`investigation_id`),
  KEY `test_id` (`test_id`),
  CONSTRAINT `laboratory_test_parameters_list_ibfk_1` FOREIGN KEY (`hospital_id`) REFERENCES `hospitals` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `laboratory_test_parameters_list_ibfk_2` FOREIGN KEY (`unit_id`) REFERENCES `hospital_locations` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `laboratory_test_parameters_list_ibfk_3` FOREIGN KEY (`department_id`) REFERENCES `departments` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `laboratory_test_parameters_list_ibfk_4` FOREIGN KEY (`sub_department_id`) REFERENCES `sub_department` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `laboratory_test_parameters_list_ibfk_5` FOREIGN KEY (`investigation_id`) REFERENCES `laboratory_investigation_list` (`id`) ON UPDATE CASCADE,
  CONSTRAINT `laboratory_test_parameters_list_ibfk_6` FOREIGN KEY (`test_id`) REFERENCES `laboratory_test_list` (`id`) ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=36 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `staffs`
--

DROP TABLE IF EXISTS `staffs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `staffs` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` varchar(255) NOT NULL,
  `department_id` int NOT NULL,
  `qualification` varchar(255) DEFAULT NULL,
  `work_exp` varchar(255) DEFAULT NULL,
  `first_name` varchar(255) NOT NULL,
  `last_name` varchar(255) DEFAULT NULL,
  `email` varchar(255) NOT NULL,
  `marital_status` varchar(255) DEFAULT NULL,
  `date_of_joining` datetime NOT NULL,
  `gender` varchar(255) DEFAULT NULL,
  `blood_group` varchar(255) DEFAULT NULL,
  `overtime_allowed` tinyint(1) DEFAULT NULL,
  `working_on_holidays` tinyint(1) DEFAULT NULL,
  `notes` varchar(255) DEFAULT NULL,
  `upload_photo` blob,
  `user_id` varchar(255) DEFAULT NULL,
  `password` varchar(255) DEFAULT NULL,
  `is_active` tinyint(1) DEFAULT NULL,
  `identification_number` varchar(255) DEFAULT NULL,
  `hospital_id` int NOT NULL,
  `unit_id` int NOT NULL,
  `specialization_id` int NOT NULL,
  `role_id` int DEFAULT NULL,
  `designation_id` int DEFAULT NULL,
  `salutation` varchar(255) DEFAULT NULL,
  `middle_name` varchar(255) DEFAULT NULL,
  `employee_type` varchar(255) NOT NULL,
  `date_of_birth` datetime DEFAULT NULL,
  `phone` varchar(255) NOT NULL,
  `emergency_contact` varchar(255) DEFAULT NULL,
  `national_identification` varchar(255) DEFAULT NULL,
  `cur_street` varchar(255) DEFAULT NULL,
  `cur_city` varchar(255) DEFAULT NULL,
  `cur_state` varchar(255) DEFAULT NULL,
  `cur_pincode` int DEFAULT NULL,
  `per_street` varchar(255) DEFAULT NULL,
  `per_city` varchar(255) DEFAULT NULL,
  `per_state` varchar(255) DEFAULT NULL,
  `per_pincode` int DEFAULT NULL,
  `createdAt` datetime DEFAULT NULL,
  `updatedAt` datetime DEFAULT NULL,
  `doctor_registration_no` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
  `doctor_fee` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `email` (`email`),
  UNIQUE KEY `email_2` (`email`),
  UNIQUE KEY `email_3` (`email`),
  UNIQUE KEY `email_4` (`email`),
  UNIQUE KEY `email_5` (`email`),
  UNIQUE KEY `email_6` (`email`),
  UNIQUE KEY `email_7` (`email`),
  KEY `hospital_id` (`hospital_id`),
  KEY `unit_id` (`unit_id`),
  KEY `role_id` (`role_id`),
  KEY `designation_id` (`designation_id`),
  KEY `specialization_id` (`specialization_id`),
  KEY `department_id` (`department_id`),
  CONSTRAINT `staffs_ibfk_32` FOREIGN KEY (`department_id`) REFERENCES `departments` (`id`),
  CONSTRAINT `staffs_ibfk_33` FOREIGN KEY (`hospital_id`) REFERENCES `hospitals` (`id`),
  CONSTRAINT `staffs_ibfk_34` FOREIGN KEY (`unit_id`) REFERENCES `hospital_locations` (`id`),
  CONSTRAINT `staffs_ibfk_35` FOREIGN KEY (`specialization_id`) REFERENCES `specialization` (`id`),
  CONSTRAINT `staffs_ibfk_36` FOREIGN KEY (`role_id`) REFERENCES `roles` (`id`),
  CONSTRAINT `staffs_ibfk_37` FOREIGN KEY (`designation_id`) REFERENCES `staff_designations` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=58 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2025-11-10 11:59:11
