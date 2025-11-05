import os
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain.chains import RetrievalQA
from langchain.memory import ConversationBufferWindowMemory
from langchain.chains import ConversationalRetrievalChain
from langchain.docstore.document import Document
from langchain_pinecone import PineconeVectorStore

load_dotenv()

class FAQRAGSystem:
    def __init__(self):
        # Initialize Pinecone with new API
        self.pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
        
        self.index_name = os.getenv("PINECONE_INDEX_NAME", "clinic-faq-index")
        self.embeddings = OpenAIEmbeddings(openai_api_key=os.getenv("OPENAI_API_KEY"))
        
        # Create index if it doesn't exist
        self._create_pinecone_index_if_not_exists()
        
        # Get the index
        self.index = self.pc.Index(self.index_name)
        
        # Initialize vector store
        self._initialize_vector_store()
        
        # Initialize LLM and chains
        self._initialize_chains()
        
    def _create_pinecone_index_if_not_exists(self):
        """Create Pinecone index if it doesn't exist using ServerlessSpec"""
        try:
            existing_indexes = [index.name for index in self.pc.list_indexes()]
            
            if self.index_name not in existing_indexes:
                print(f"Creating Pinecone serverless index: {self.index_name}")
                self.pc.create_index(
                    name=self.index_name,
                    dimension=1536,  # OpenAI embeddings dimension
                    metric="cosine",
                    spec=ServerlessSpec(
                        cloud="aws",
                        region="us-east-1"
                    )
                )
                print(f"Index {self.index_name} created successfully!")
                
                # Wait for index to be ready
                import time
                time.sleep(5)
            else:
                print(f"Index {self.index_name} already exists")
                
        except Exception as e:
            print(f"Error creating Pinecone index: {e}")
            raise
    
    def _initialize_vector_store(self):
        """Initialize vector store and load FAQ data"""
        try:
            # Create vector store using PineconeVectorStore
            self.vectorstore = PineconeVectorStore(
                index=self.index,
                embedding=self.embeddings,
                text_key="text"
            )
            
            # Load FAQ data if index is empty
            self._load_faq_data()
            
        except Exception as e:
            print(f"Error initializing vector store: {e}")
            raise
    
    def _load_faq_data(self):
        """Load FAQ documents into vector store"""
        # Check if index has data
        stats = self.index.describe_index_stats()
        
        if stats.total_vector_count == 0:
            print("📚 Loading FAQ data into Pinecone...")
            
            faq_data = [
                {
                    "question": "What are your clinic hours?",
                    "answer": "We are open Monday-Friday 8:00 AM - 6:00 PM, Saturday 9:00 AM - 2:00 PM. Closed on Sundays."
                },
                {
                    "question": "Do you accept insurance?",
                    "answer": "Yes, we accept most major insurance plans including Blue Cross, Aetna, UnitedHealthcare, and Medicare."
                },
                {
                    "question": "How do I schedule an appointment?",
                    "answer": "You can schedule appointments through our online booking system, by calling (555) 123-4567, or using our mobile app."
                },
                {
                    "question": "What services do you offer?",
                    "answer": "We offer general checkups, vaccinations, lab tests, minor procedures, chronic disease management, and preventive care."
                },
                {
                    "question": "Do I need a referral?",
                    "answer": "Most insurance plans do not require a referral for primary care visits. However, specialist visits may require one."
                },
                {
                    "question": "What should I bring to my appointment?",
                    "answer": "Please bring your insurance card, photo ID, list of current medications, and any relevant medical records."
                },
                {
                    "question": "How do I cancel or reschedule?",
                    "answer": "You can cancel or reschedule by calling us at (555) 123-4567 or through our online portal. Please give 24 hours notice."
                },
                {
                    "question": "Do you offer telehealth appointments?",
                    "answer": "Yes, we offer video consultations for follow-ups, prescription refills, and non-emergency consultations."
                },
            ]
            
            documents = []
            for item in faq_data:
                doc = Document(
                    page_content=f"Q: {item['question']}\nA: {item['answer']}",
                    metadata={"question": item["question"]}
                )
                documents.append(doc)
            
            # Add documents to vector store
            self.vectorstore.add_documents(documents)
            print(f"Loaded {len(documents)} FAQ documents")
        else:
            print(f"Index already has {stats.total_vector_count} vectors")
    
    def _initialize_chains(self):
        """Initialize LangChain QA chains"""
        self.llm = ChatOpenAI(
            temperature=0.7,
            model_name=os.getenv("LLM_MODEL", "gpt-3.5-turbo"),
            openai_api_key=os.getenv("OPENAI_API_KEY")
        )
        
        # Simple QA chain
        self.qa_chain = RetrievalQA.from_chain_type(
            llm=self.llm,
            chain_type="stuff",
            retriever=self.vectorstore.as_retriever(search_kwargs={"k": 3}),
            return_source_documents=True
        )
        
        # Conversational chain with memory
        self.memory = ConversationBufferWindowMemory(
            k=5,
            memory_key="chat_history",
            return_messages=True,
            output_key="answer"
        )
        
        self.conversational_chain = ConversationalRetrievalChain.from_llm(
            llm=self.llm,
            retriever=self.vectorstore.as_retriever(search_kwargs={"k": 3}),
            memory=self.memory,
            return_source_documents=True
        )
    
    def ask_question(self, question: str, use_context: bool = False):
        """Ask a question using RAG"""
        try:
            if use_context:
                result = self.conversational_chain({"question": question})
            else:
                result = self.qa_chain({"query": question})
            
            return {
                "answer": result["answer"],
                "sources": [doc.page_content for doc in result.get("source_documents", [])],
                "confidence": 0.85,
                "context_id": "session_1"
            }
        except Exception as e:
            print(f"Error in ask_question: {e}")
            raise
    
    def ask_with_context(self, question: str):
        """Ask question with conversation context"""
        return self.ask_question(question, use_context=True)
    
    def clear_context(self):
        """Clear conversation memory"""
        self.memory.clear()
    
    def get_similar_documents(self, question: str, k: int = 3):
        """Get similar documents for debugging"""
        docs = self.vectorstore.similarity_search(question, k=k)
        return [{"content": doc.page_content, "metadata": doc.metadata} for doc in docs]