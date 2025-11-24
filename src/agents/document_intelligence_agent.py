"""
Document Intelligence Agent - Task 11
Palm Plantation Intelligence System

This module provides a conversational interface for document processing,
OCR, and structured data extraction using Nemotron.
"""

import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
from sqlalchemy.orm import Session

from services.ocr_processor import OCRProcessor, DocumentType, HarvestReportData
from llm.nemotron_client import NemotronClient


class DocumentIntelligenceAgent:
    """
    Conversational agent for document intelligence.

    Provides natural language interface for:
    - Document OCR and text extraction
    - Harvest report processing
    - Table extraction
    - Structured data validation
    - Document type classification
    """

    def __init__(self, db: Optional[Session] = None):
        """
        Initialize document intelligence agent.

        Args:
            db: Optional database session
        """
        self.db = db
        self.nemotron = NemotronClient()
        self.ocr_processor = OCRProcessor()
        self.processing_history = []

    async def process_harvest_report(
        self,
        report_pdf: bytes,
        validate_data: bool = True
    ) -> Dict[str, Any]:
        """
        Process harvest report with structured extraction.

        Args:
            report_pdf: Harvest report PDF bytes
            validate_data: Whether to validate extracted data

        Returns:
            Dictionary with extraction results
        """
        start_time = time.time()

        try:
            # Extract harvest report data
            harvest_data = await self.ocr_processor.extract_harvest_report(report_pdf)

            # Validate if requested
            validation_result = None
            if validate_data:
                validation_result = self.ocr_processor.get_extraction_quality_report(harvest_data)

            # Generate insights
            insights = self._generate_report_insights(harvest_data, validation_result)

            response_time = time.time() - start_time

            result = {
                'status': 'success',
                'harvest_report': harvest_data.to_dict(),
                'validation': validation_result,
                'insights': insights,
                'metadata': {
                    'processing_time': round(response_time, 3),
                    'timestamp': datetime.now().isoformat(),
                    'agent': 'document_intelligence_agent',
                    'data_validated': validate_data
                }
            }

            # Store in history
            self.processing_history.append({
                'timestamp': datetime.now(),
                'document_type': 'harvest_report',
                'confidence': harvest_data.confidence,
                'quality_score': validation_result['quality_score'] if validation_result else 0,
                'processing_time': response_time
            })

            return result

        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'processing_time': time.time() - start_time
            }

    def _generate_report_insights(
        self,
        harvest_data: HarvestReportData,
        validation_result: Optional[Dict[str, Any]]
    ) -> List[str]:
        """Generate insights from harvest report."""
        insights = []

        # Quality insights
        if harvest_data.quality_grade in ['A', 'A+']:
            insights.append(f"High quality harvest (Grade {harvest_data.quality_grade})")
        elif harvest_data.quality_grade in ['B', 'B+']:
            insights.append(f"Good quality harvest (Grade {harvest_data.quality_grade})")
        else:
            insights.append(f"Average quality harvest (Grade {harvest_data.quality_grade})")

        # TBS insights
        if harvest_data.tbs_received > 0:
            if harvest_data.total_weight > 0:
                recovery_rate = (harvest_data.total_weight / harvest_data.tbs_received * 100) if harvest_data.tbs_received > 0 else 0
                insights.append(f"TBS recovery rate: {recovery_rate:.1f}%")

            # Compare to typical
            if harvest_data.tbs_received > 15000:
                insights.append("High TBS volume - excellent harvest")
            elif harvest_data.tbs_received < 5000:
                insights.append("Low TBS volume - may indicate operational issues")

        # Block analysis
        if harvest_data.blocks:
            unique_blocks = len(set(block.get('block', '') for block in harvest_data.blocks))
            total_blocks = len(harvest_data.blocks)

            if unique_blocks == total_blocks:
                insights.append(f"Harvested from {total_blocks} different blocks")
            else:
                insights.append(f"Multiple entries from {unique_blocks} blocks")

            # Find best and worst performing blocks
            if len(harvest_data.blocks) > 1:
                sorted_blocks = sorted(
                    harvest_data.blocks,
                    key=lambda x: x.get('tbs_amount', 0),
                    reverse=True
                )

                best_block = sorted_blocks[0]
                worst_block = sorted_blocks[-1]

                if best_block.get('block') and worst_block.get('block'):
                    insights.append(
                        f"Best block: {best_block['block']} ({best_block.get('tbs_amount', 0):,} kg)"
                    )
                    insights.append(
                        f"Lowest block: {worst_block['block']} ({worst_block.get('tbs_amount', 0):,} kg)"
                    )

        # Moisture and FFB insights
        if harvest_data.moisture_content > 0:
            if harvest_data.moisture_content < 20:
                insights.append("Optimal moisture content (<20%)")
            elif harvest_data.moisture_content > 25:
                insights.append("High moisture content - may affect processing")

        if harvest_data.ffb_percentage > 0:
            if harvest_data.ffb_percentage > 90:
                insights.append("Excellent FFB content (>90%)")
            elif harvest_data.ffb_percentage < 85:
                insights.append("Low FFB content - investigate fruit quality")

        # Validation insights
        if validation_result:
            score = validation_result['quality_score']
            grade = validation_result['grade']

            if grade == 'A':
                insights.append("Data extraction quality: Excellent")
            elif grade == 'B':
                insights.append("Data extraction quality: Good")
            else:
                insights.append(f"Data extraction needs attention (Grade {grade})")

            if validation_result['issues']:
                insights.append(f"Note: {len(validation_result['issues'])} extraction issues detected")

        return insights

    async def process_document(
        self,
        document_data: bytes,
        document_type: Optional[str] = None,
        task: str = "general"
    ) -> Dict[str, Any]:
        """
        Process general document with OCR.

        Args:
            document_data: Document bytes
            document_type: Optional document type
            task: Processing task

        Returns:
            Dictionary with processing results
        """
        start_time = time.time()

        try:
            # Classify document if type not provided
            if not document_type:
                classification = await self.ocr_processor.classify_document_type(document_data)
                document_type = classification['document_type']

            # Process document
            doc_data = await self.ocr_processor.process_document(document_data, task)

            # Extract tables if present
            tables = []
            if doc_data.tables:
                tables = await self.ocr_processor.extract_tables(document_data)

            # Generate summary
            summary = self._generate_document_summary(doc_data, document_type)

            response_time = time.time() - start_time

            result = {
                'status': 'success',
                'document': {
                    'type': document_type,
                    'text_content': doc_data.text_content,
                    'tables': [t.to_dict() for t in tables],
                    'metadata': doc_data.metadata,
                    'confidence': doc_data.confidence
                },
                'summary': summary,
                'metadata': {
                    'processing_time': round(response_time, 3),
                    'timestamp': datetime.now().isoformat(),
                    'agent': 'document_intelligence_agent',
                    'task': task
                }
            }

            # Store in history
            self.processing_history.append({
                'timestamp': datetime.now(),
                'document_type': document_type,
                'confidence': doc_data.confidence,
                'tables_extracted': len(tables),
                'processing_time': response_time
            })

            return result

        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'processing_time': time.time() - start_time
            }

    def _generate_document_summary(self, doc_data, document_type: str) -> Dict[str, Any]:
        """Generate document summary."""
        text_length = len(doc_data.text_content)
        word_count = len(doc_data.text_content.split())

        summary = {
            'document_type': document_type,
            'text_stats': {
                'characters': text_length,
                'words': word_count,
                'lines': doc_data.text_content.count('\n') + 1
            },
            'tables_found': len(doc_data.tables),
            'extraction_confidence': doc_data.confidence,
            'key_fields': self._extract_key_fields(doc_data.text_content, document_type)
        }

        return summary

    def _extract_key_fields(self, text: str, doc_type: str) -> List[str]:
        """Extract key fields from document text."""
        key_fields = []

        # Common fields
        import re

        date_matches = re.findall(r'\d{4}-\d{2}-\d{2}', text)
        if date_matches:
            key_fields.append(f"Dates: {', '.join(date_matches[:3])}")

        amount_matches = re.findall(r'[\d,]+\.?\d*', text)
        if amount_matches:
            key_fields.append(f"Numeric values: {len(amount_matches)} found")

        # Type-specific fields
        if doc_type == DocumentType.HARVEST_REPORT.value:
            if 'tbs' in text.lower():
                key_fields.append("TBS data present")
            if 'quality' in text.lower():
                key_fields.append("Quality grades present")
        elif doc_type == DocumentType.INVOICE.value:
            if 'amount' in text.lower():
                key_fields.append("Amount values present")
        elif doc_type == DocumentType.QUALITY_CERTIFICATE.value:
            if 'certificate' in text.lower():
                key_fields.append("Certificate number present")

        return key_fields[:5]  # Top 5 key fields

    async def batch_process_documents(
        self,
        documents: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Process multiple documents in batch.

        Args:
            documents: List of document dictionaries with 'data' and 'type' keys

        Returns:
            Dictionary with batch processing results
        """
        start_time = time.time()

        try:
            # Process documents by type
            harvest_reports = []
            other_documents = []

            for doc in documents:
                doc_type = doc.get('type', '').lower()
                if 'harvest' in doc_type or 'report' in doc_type:
                    harvest_reports.append(doc)
                else:
                    other_documents.append(doc)

            # Process harvest reports
            harvest_results = []
            if harvest_reports:
                harvest_tasks = [
                    self.process_harvest_report(doc['data'])
                    for doc in harvest_reports
                ]
                harvest_results = await asyncio.gather(*harvest_tasks, return_exceptions=True)

            # Process other documents
            other_results = []
            if other_documents:
                other_tasks = [
                    self.process_document(doc['data'], doc.get('type'))
                    for doc in other_documents
                ]
                other_results = await asyncio.gather(*other_tasks, return_exceptions=True)

            # Compile results
            all_results = []
            for i, result in enumerate(harvest_results):
                if isinstance(result, Exception):
                    all_results.append({
                        'index': i,
                        'document_type': 'harvest_report',
                        'status': 'error',
                        'error': str(result)
                    })
                else:
                    all_results.append({
                        'index': i,
                        'document_type': 'harvest_report',
                        'status': 'success',
                        'result': result
                    })

            for i, result in enumerate(other_results):
                if isinstance(result, Exception):
                    all_results.append({
                        'index': len(harvest_reports) + i,
                        'document_type': 'general',
                        'status': 'error',
                        'error': str(result)
                    })
                else:
                    all_results.append({
                        'index': len(harvest_reports) + i,
                        'document_type': 'general',
                        'status': 'success',
                        'result': result
                    })

            # Calculate summary statistics
            total = len(all_results)
            successful = len([r for r in all_results if r['status'] == 'success'])
            avg_confidence = 0.0
            if successful > 0:
                confidences = [
                    r['result']['harvest_report']['confidence']
                    for r in all_results
                    if r['status'] == 'success' and 'harvest_report' in r['result']
                ]
                if confidences:
                    avg_confidence = sum(confidences) / len(confidences)

            response_time = time.time() - start_time

            return {
                'status': 'success',
                'batch_summary': {
                    'total_documents': total,
                    'successful': successful,
                    'failed': total - successful,
                    'success_rate': successful / total if total > 0 else 0,
                    'avg_confidence': round(avg_confidence, 3),
                    'processing_time': round(response_time, 3)
                },
                'results': all_results
            }

        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'processing_time': time.time() - start_time
            }

    async def extract_tables_from_document(
        self,
        document_data: bytes
    ) -> Dict[str, Any]:
        """
        Extract tables from document.

        Args:
            document_data: Document bytes

        Returns:
            Dictionary with extracted tables
        """
        start_time = time.time()

        try:
            # Extract tables
            tables = await self.ocr_processor.extract_tables(document_data)

            # Process each table
            processed_tables = []
            for table in tables:
                processed_table = {
                    'headers': table.headers,
                    'rows': table.rows,
                    'row_count': len(table.rows),
                    'column_count': len(table.headers),
                    'confidence': table.confidence,
                    'page': table.page_number
                }
                processed_tables.append(processed_table)

            response_time = time.time() - start_time

            return {
                'status': 'success',
                'tables': processed_tables,
                'summary': {
                    'total_tables': len(processed_tables),
                    'total_rows': sum(t['row_count'] for t in processed_tables),
                    'avg_confidence': round(
                        sum(t['confidence'] for t in processed_tables) / len(processed_tables), 3
                    ) if processed_tables else 0
                },
                'metadata': {
                    'processing_time': round(response_time, 3),
                    'timestamp': datetime.now().isoformat()
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'processing_time': time.time() - start_time
            }

    def get_processing_statistics(self) -> Dict[str, Any]:
        """Get document processing statistics."""
        if not self.processing_history:
            return {
                'status': 'no_data',
                'message': 'No documents processed yet'
            }

        # Calculate statistics
        total = len(self.processing_history)
        avg_time = sum(h['processing_time'] for h in self.processing_history) / total

        # Group by document type
        by_type = {}
        for h in self.processing_history:
            doc_type = h.get('document_type', 'unknown')
            by_type[doc_type] = by_type.get(doc_type, 0) + 1

        # Average confidence
        confidences = [h.get('confidence', 0) for h in self.processing_history if 'confidence' in h]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0

        return {
            'status': 'success',
            'statistics': {
                'total_documents': total,
                'avg_processing_time': round(avg_time, 3),
                'avg_confidence': round(avg_confidence, 3),
                'by_document_type': by_type,
                'recent_activity': self.processing_history[-10:] if len(self.processing_history) > 10 else self.processing_history
            }
        }

    def get_capabilities(self) -> Dict[str, Any]:
        """Get document intelligence capabilities."""
        return {
            'status': 'success',
            'capabilities': {
                'document_processing': {
                    'supported_types': [t.value for t in DocumentType],
                    'features': [
                        'text_extraction',
                        'document_classification',
                        'structured_data_extraction',
                        'table_detection'
                    ]
                },
                'harvest_reports': {
                    'features': [
                        'harvest_data_extraction',
                        'block_analysis',
                        'quality_grading',
                        'moisture_analysis',
                        'validation',
                        'insight_generation'
                    ],
                    'extracted_fields': [
                        'date',
                        'report_id',
                        'tbs_received',
                        'quality_grade',
                        'moisture_content',
                        'ffb_percentage',
                        'blocks',
                        'processing_notes'
                    ]
                },
                'ocr_features': {
                    'table_extraction': True,
                    'form_processing': True,
                    'handwritten_text': True,
                    'multiple_languages': True
                },
                'batch_processing': {
                    'max_batch_size': 50,
                    'parallel_processing': True,
                    'error_handling': True
                }
            },
            'supported_formats': {
                'input': ['PDF', 'PNG', 'JPEG', 'BMP', 'TIFF', 'DOCX'],
                'output': ['structured_data', 'json', 'csv']
            },
            'processing_stats': self.get_processing_statistics()
        }

    def clear_history(self) -> None:
        """Clear processing history."""
        self.processing_history.clear()