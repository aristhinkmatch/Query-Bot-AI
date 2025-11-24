"""
OCR Processor - Task 11
Palm Plantation Intelligence System

This module provides OCR and document processing capabilities for harvest reports,
invoices, and certificates using Nemotron.
"""

import asyncio
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum

from llm.nemotron_client import NemotronClient, DocumentData


@dataclass
class TableExtraction:
    """Extracted table data."""
    headers: List[str]
    rows: List[List[str]]
    confidence: float
    page_number: int
    table_index: int

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class HarvestReportData:
    """Structured harvest report data."""
    date: str
    report_id: str
    tbs_received: float
    quality_grade: str
    moisture_content: float
    ffb_percentage: float
    blocks: List[Dict[str, Any]]
    total_weight: float
    processing_notes: str
    extracted_at: datetime
    confidence: float

    def to_dict(self) -> Dict:
        result = asdict(self)
        result['extracted_at'] = self.extracted_at.isoformat()
        return result


class DocumentType(Enum):
    """Document type classifications."""
    HARVEST_REPORT = "harvest_report"
    INVOICE = "invoice"
    QUALITY_CERTIFICATE = "quality_certificate"
    PURCHASE_ORDER = "purchase_order"
    INSPECTION_REPORT = "inspection_report"
    UNKNOWN = "unknown"


class OCRProcessor:
    """
    Service for OCR and document processing.

    Features:
    - Text extraction from documents
    - Table detection and extraction
    - Structured data extraction
    - Document type classification
    - Harvest report parsing
    - Quality validation
    """

    def __init__(self):
        """Initialize OCR processor."""
        self.nemotron = NemotronClient()
        self.processing_history = []
        self.performance_stats = {
            'documents_processed': 0,
            'tables_extracted': 0,
            'total_processing_time': 0.0,
            'success_rate': 0.0
        }

    async def process_document(
        self,
        document_data: bytes,
        task: str = "general"
    ) -> DocumentData:
        """
        Process document with OCR and extraction.

        Args:
            document_data: Document bytes
            task: Extraction task type

        Returns:
            DocumentData with extracted content
        """
        return await self.nemotron.process_document(document_data, task)

    async def extract_harvest_report(
        self,
        report_pdf: bytes
    ) -> HarvestReportData:
        """
        Extract structured data from harvest report.

        Args:
            report_pdf: Harvest report PDF bytes

        Returns:
            HarvestReportData with extracted fields
        """
        start_time = time.time()

        try:
            # Process document with Nemotron
            doc_data = await self.nemotron.process_document(
                report_pdf,
                task="harvest_data"
            )

            # Parse harvest report data
            harvest_data = self._parse_harvest_report(doc_data)

            # Validate extracted data
            validated_data = self._validate_harvest_data(harvest_data)

            processing_time = time.time() - start_time

            # Update stats
            self._update_stats(processing_time, success=True)

            return validated_data

        except Exception as e:
            self._update_stats(time.time() - start_time, success=False)
            raise

    def _parse_harvest_report(self, doc_data: DocumentData) -> Dict[str, Any]:
        """Parse harvest report from document data."""
        text = doc_data.text_content
        tables = doc_data.tables

        # Extract basic fields from text
        extracted = {
            'date': self._extract_date(text),
            'report_id': self._extract_report_id(text),
            'tbs_received': self._extract_numeric_value(text, 'TBS'),
            'quality_grade': self._extract_quality_grade(text),
            'moisture_content': self._extract_numeric_value(text, 'moisture'),
            'ffb_percentage': self._extract_numeric_value(text, 'FFB'),
            'processing_notes': self._extract_notes(text),
            'extracted_at': datetime.now(),
            'confidence': doc_data.confidence
        }

        # Extract block data from tables
        if tables:
            extracted['blocks'] = self._extract_blocks_from_tables(tables)
            extracted['total_weight'] = self._calculate_total_weight(extracted['blocks'])
        else:
            extracted['blocks'] = []
            extracted['total_weight'] = extracted.get('tbs_received', 0)

        return extracted

    def _extract_date(self, text: str) -> str:
        """Extract date from text."""
        import re

        # Common date patterns
        patterns = [
            r'date:\s*(\d{4}-\d{2}-\d{2})',
            r'(\d{1,2}[/-]\d{1,2}[/-]\d{4})',
            r'(\d{4}[/-]\d{1,2}[/-]\d{1,2})'
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)

        return datetime.now().strftime('%Y-%m-%d')

    def _extract_report_id(self, text: str) -> str:
        """Extract report ID from text."""
        import re

        patterns = [
            r'report\s*id:\s*([A-Z0-9-]+)',
            r'ref[:\s#]+([A-Z0-9-]+)',
            r'report\s*#:\s*([A-Z0-9-]+)'
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)

        return f"HR-{int(time.time())}"

    def _extract_numeric_value(self, text: str, field_name: str) -> float:
        """Extract numeric value for field."""
        import re

        patterns = [
            rf'{field_name}[:\s]+([\d,]+\.?\d*)',
            rf'{field_name}\s*=\s*([\d,]+\.?\d*)'
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value_str = match.group(1).replace(',', '')
                try:
                    return float(value_str)
                except ValueError:
                    continue

        return 0.0

    def _extract_quality_grade(self, text: str) -> str:
        """Extract quality grade from text."""
        import re

        # Look for grade indicators
        grade_patterns = [
            r'quality[:\s]+([A-D][+-]?)',
            r'grade[:\s]+([A-D][+-]?)',
            r'class[:\s]+([A-D][+-]?)'
        ]

        for pattern in grade_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).upper()

        return 'C'  # Default grade

    def _extract_notes(self, text: str) -> str:
        """Extract processing notes from text."""
        import re

        # Look for notes section
        patterns = [
            r'notes[:\s]+(.{0,200})',
            r'remarks[:\s]+(.{0,200})',
            r'comments[:\s]+(.{0,200})'
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                notes = match.group(1).strip()
                # Remove newlines and limit length
                notes = ' '.join(notes.split()[:50])
                return notes

        return ''

    def _extract_blocks_from_tables(self, tables: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract block data from tables."""
        blocks = []

        for table in tables:
            headers = table.get('headers', [])
            rows = table.get('rows', [])

            # Find column indices
            date_idx = self._find_column_index(headers, ['date', 'tanggal'])
            block_idx = self._find_column_index(headers, ['block', 'lokasi', 'section'])
            tbs_idx = self._find_column_index(headers, ['tbs', 'weight', 'kg'])
            quality_idx = self._find_column_index(headers, ['quality', 'grade', 'class'])

            # Extract block data
            for row in rows:
                if len(row) > max(date_idx or 0, block_idx or 0, tbs_idx or 0):
                    block_data = {
                        'date': row[date_idx] if date_idx is not None else '',
                        'block': row[block_idx] if block_idx is not None else '',
                        'tbs_amount': self._parse_numeric(row[tbs_idx]) if tbs_idx is not None else 0,
                        'quality': row[quality_idx] if quality_idx is not None else ''
                    }

                    # Only add if block is not empty
                    if block_data['block']:
                        blocks.append(block_data)

        return blocks

    def _find_column_index(self, headers: List[str], keywords: List[str]) -> Optional[int]:
        """Find column index by keyword."""
        for i, header in enumerate(headers):
            header_lower = header.lower()
            for keyword in keywords:
                if keyword in header_lower:
                    return i
        return None

    def _parse_numeric(self, value: str) -> float:
        """Parse numeric value from string."""
        if not value:
            return 0.0

        # Remove non-numeric characters except decimal point
        import re
        cleaned = re.sub(r'[^\d.]', '', str(value))

        try:
            return float(cleaned)
        except ValueError:
            return 0.0

    def _calculate_total_weight(self, blocks: List[Dict[str, Any]]) -> float:
        """Calculate total weight from blocks."""
        return sum(block.get('tbs_amount', 0) for block in blocks)

    def _validate_harvest_data(self, data: Dict[str, Any]) -> HarvestReportData:
        """Validate and structure harvest report data."""
        return HarvestReportData(
            date=data.get('date', datetime.now().strftime('%Y-%m-%d')),
            report_id=data.get('report_id', 'Unknown'),
            tbs_received=data.get('tbs_received', 0),
            quality_grade=data.get('quality_grade', 'C'),
            moisture_content=data.get('moisture_content', 0),
            ffb_percentage=data.get('ffb_percentage', 0),
            blocks=data.get('blocks', []),
            total_weight=data.get('total_weight', 0),
            processing_notes=data.get('processing_notes', ''),
            extracted_at=data.get('extracted_at', datetime.now()),
            confidence=data.get('confidence', 0.85)
        )

    async def classify_document_type(self, document_data: bytes) -> Dict[str, Any]:
        """
        Classify document type.

        Args:
            document_data: Document bytes

        Returns:
            Dictionary with classification result
        """
        start_time = time.time()

        # Process document for text extraction
        doc_data = await self.nemotron.process_document(document_data, task="classification")

        # Classify based on text content
        text = doc_data.text_content.lower()
        confidence = doc_data.confidence

        # Determine document type
        document_type = DocumentType.UNKNOWN
        type_confidence = 0.5

        if any(keyword in text for keyword in ['harvest', 'tbs', 'ffb', 'bunch']):
            document_type = DocumentType.HARVEST_REPORT
            type_confidence = 0.95
        elif any(keyword in text for keyword in ['invoice', 'bill', 'amount due', 'payment']):
            document_type = DocumentType.INVOICE
            type_confidence = 0.90
        elif any(keyword in text for keyword in ['certificate', 'quality', 'inspection']):
            document_type = DocumentType.QUALITY_CERTIFICATE
            type_confidence = 0.88
        elif any(keyword in text for keyword in ['purchase', 'order', 'request']):
            document_type = DocumentType.PURCHASE_ORDER
            type_confidence = 0.85

        processing_time = time.time() - start_time

        return {
            'status': 'success',
            'document_type': document_type.value,
            'confidence': type_confidence,
            'text_preview': doc_data.text_content[:200] + '...',
            'processing_time': processing_time
        }

    async def extract_tables(
        self,
        document_data: bytes
    ) -> List[TableExtraction]:
        """
        Extract tables from document.

        Args:
            document_data: Document bytes

        Returns:
            List of extracted tables
        """
        start_time = time.time()

        # Process document
        doc_data = await self.nemotron.process_document(document_data, task="table_extraction")

        tables = []

        for i, table in enumerate(doc_data.tables):
            extraction = TableExtraction(
                headers=table.get('headers', []),
                rows=table.get('rows', []),
                confidence=doc_data.confidence,
                page_number=1,  # Simplified
                table_index=i
            )
            tables.append(extraction)

        self.performance_stats['tables_extracted'] += len(tables)

        return tables

    async def batch_process_documents(
        self,
        documents: List[bytes],
        task: str = "general"
    ) -> List[Dict[str, Any]]:
        """
        Process multiple documents in batch.

        Args:
            documents: List of document bytes
            task: Extraction task

        Returns:
            List of processing results
        """
        tasks = []
        for doc in documents:
            if task == "harvest_data":
                tasks.append(self.extract_harvest_report(doc))
            else:
                tasks.append(self.process_document(doc, task))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Convert exceptions to error results
        final_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                final_results.append({
                    'status': 'error',
                    'error': str(result),
                    'document_index': i
                })
            else:
                final_results.append({
                    'status': 'success',
                    'document_index': i,
                    'result': result.to_dict() if hasattr(result, 'to_dict') else result
                })

        return final_results

    def _update_stats(self, processing_time: float, success: bool) -> None:
        """Update performance statistics."""
        self.performance_stats['documents_processed'] += 1
        self.performance_stats['total_processing_time'] += processing_time

        # Calculate success rate
        total = self.performance_stats['documents_processed']
        successes = int(self.performance_stats['success_rate'] * (total - 1))
        if success:
            successes += 1
        self.performance_stats['success_rate'] = successes / total

    def get_processing_statistics(self) -> Dict[str, Any]:
        """Get OCR processing statistics."""
        return {
            'status': 'success',
            'performance': {
                'documents_processed': self.performance_stats['documents_processed'],
                'tables_extracted': self.performance_stats['tables_extracted'],
                'avg_processing_time': round(
                    self.performance_stats['total_processing_time'] /
                    max(1, self.performance_stats['documents_processed']), 3
                ),
                'total_processing_time': round(
                    self.performance_stats['total_processing_time'], 2
                ),
                'success_rate': round(self.performance_stats['success_rate'], 3)
            },
            'supported_document_types': [t.value for t in DocumentType],
            'capabilities': {
                'ocr': True,
                'table_extraction': True,
                'document_classification': True,
                'structured_data_extraction': True,
                'harvest_report_parsing': True
            },
            'supported_formats': {
                'input': ['PDF', 'PNG', 'JPEG', 'BMP', 'TIFF'],
                'output': ['structured_data', 'json', 'csv']
            }
        }

    def get_extraction_quality_report(self, harvest_data: HarvestReportData) -> Dict[str, Any]:
        """Generate extraction quality report."""
        score = 0.0
        issues = []

        # Check required fields
        if harvest_data.date:
            score += 15
        else:
            issues.append('Missing date')

        if harvest_data.tbs_received > 0:
            score += 20
        else:
            issues.append('Missing TBS amount')

        if harvest_data.quality_grade:
            score += 15
        else:
            issues.append('Missing quality grade')

        if harvest_data.blocks:
            score += 20
            if len(harvest_data.blocks) > 0:
                score += 15
        else:
            issues.append('Missing block data')

        # Check data consistency
        if harvest_data.total_weight > 0 and abs(harvest_data.total_weight - harvest_data.tbs_received) < harvest_data.tbs_received * 0.1:
            score += 15
        else:
            issues.append('Inconsistent weight data')

        # Confidence bonus
        score += harvest_data.confidence * 10

        return {
            'quality_score': round(score, 1),
            'max_score': 100.0,
            'grade': self._get_quality_grade(score),
            'issues': issues,
            'recommendations': self._get_quality_recommendations(score, issues)
        }

    def _get_quality_grade(self, score: float) -> str:
        """Get quality grade from score."""
        if score >= 90:
            return 'A'
        elif score >= 80:
            return 'B'
        elif score >= 70:
            return 'C'
        elif score >= 60:
            return 'D'
        else:
            return 'F'

    def _get_quality_recommendations(self, score: float, issues: List[str]) -> List[str]:
        """Get quality improvement recommendations."""
        recommendations = []

        if score < 70:
            recommendations.append('Document quality too low - consider rescanning')

        if 'Missing TBS amount' in issues:
            recommendations.append('TBS data extraction failed - verify document clarity')

        if 'Missing block data' in issues:
            recommendations.append('Table detection failed - ensure tables are clearly formatted')

        if len(issues) > 3:
            recommendations.append('Multiple extraction failures - document may need manual review')

        if not recommendations:
            recommendations.append('Good extraction quality - data ready for use')

        return recommendations